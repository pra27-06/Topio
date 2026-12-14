"""Playwright (Headless Chromium) + KaTeX PDF & 9:16 Cheat Sheet Renderer."""

from __future__ import annotations

import asyncio
import base64
import gc
import html as html_lib
import re
import sys
import warnings
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from app.schemas.assignment import AssignmentSolutionDocument
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import DiagramAsset, DiagramReference, FlowchartBlock
from app.schemas.envelope import TopioRenderPayload
from app.schemas.notes import SchoolNotesDocument
from app.services.themes.registry import get_theme

_TEMPLATES_DIR = Path(__file__).parent / "templates"
_KATEX_DIST_DIR = Path(__file__).parent / "assets" / "katex"
_BRANDING_DIR = Path(__file__).parent / "assets" / "branding"


@lru_cache(maxsize=4)
def _load_branding_data_uri(filename: str) -> str | None:
    path = _BRANDING_DIR / filename
    if not path.exists():
        return None
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


@dataclass
class RenderArtifacts:
    pdf_path: Path
    png_path: Optional[Path] = None


_TEXT_MACRO_RE = re.compile(r"\\text\{([^{}]+)\}")


def _sanitize_katex_latex(text: str) -> str:
    """Escape unescaped `&` and `~` inside `\\text{...}` so KaTeX renders operators cleanly."""
    def _fix_text_macro(m: re.Match[str]) -> str:
        inner = re.sub(r"(?<!\\)&", r"\&", m.group(1))
        inner = re.sub(r"(?<!\\)~", r"\\textasciitilde{}", inner)
        return r"\text{" + inner + "}"

    return _TEXT_MACRO_RE.sub(_fix_text_macro, text)


def _ensure_display_math(text: str) -> str:
    s = _sanitize_katex_latex((text or "").strip())
    if not s:
        return ""
    if (s.startswith("$$") and s.endswith("$$")) or (s.startswith("\\[") and s.endswith("\\]")):
        return s
    if s.startswith("$") and s.endswith("$") and len(s) >= 2:
        inner = s[1:-1].strip()
        return f"$${inner}$$"
    return f"$${s}$$"


def _ensure_inline_math(text: str) -> str:
    s = _sanitize_katex_latex((text or "").strip())
    if not s:
        return ""
    if s.startswith("$") or s.startswith("\\("):
        return s
    return f"${s}$"


def _render_flowchart_svg(fc: FlowchartBlock) -> str:
    """Render a clean, non-overlapping SVG flowchart for simple diagrams."""
    nodes = fc.nodes
    if not nodes:
        return ""

    is_lr = fc.direction == "LR"
    box_w = 135
    box_h = 42
    gap = 34
    pad = 16

    positions: dict[str, tuple[int, int]] = {}
    for idx, node in enumerate(nodes):
        if is_lr:
            x = pad + idx * (box_w + gap)
            y = pad
        else:
            x = pad
            y = pad + idx * (box_h + gap)
        positions[node.id] = (x, y)

    if is_lr:
        svg_w = pad * 2 + len(nodes) * box_w + max(0, len(nodes) - 1) * gap
        svg_h = pad * 2 + box_h + 18
    else:
        svg_w = pad * 2 + box_w + 130
        svg_h = pad * 2 + len(nodes) * box_h + max(0, len(nodes) - 1) * gap

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {svg_w} {svg_h}" '
        f'style="max-width:100%; height:auto;">',
        '<defs><marker id="topio-arrow" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">'
        '<polygon points="0 0, 8 3.5, 0 7" fill="#334155"/></marker></defs>',
    ]

    for edge in fc.edges:
        if edge.from_id not in positions or edge.to_id not in positions:
            continue
        x1, y1 = positions[edge.from_id]
        x2, y2 = positions[edge.to_id]
        if is_lr:
            sx, sy = x1 + box_w, y1 + box_h // 2
            ex, ey = x2, y2 + box_h // 2
        else:
            sx, sy = x1 + box_w // 2, y1 + box_h
            ex, ey = x2 + box_w // 2, y2

        parts.append(
            f'<line x1="{sx}" y1="{sy}" x2="{ex}" y2="{ey}" '
            f'stroke="#334155" stroke-width="1.6" marker-end="url(#topio-arrow)"/>'
        )
        if edge.label:
            mx = (sx + ex) // 2 + (0 if is_lr else 8)
            my = (sy + ey) // 2 - (6 if is_lr else 0)
            parts.append(
                f'<text x="{mx}" y="{my}" font-size="10" fill="#475569" '
                f'text-anchor="{"middle" if is_lr else "start"}">{html_lib.escape(edge.label)}</text>'
            )

    for node in nodes:
        x, y = positions[node.id]
        label = html_lib.escape(node.label[:42])
        parts.append(
            f'<rect x="{x}" y="{y}" width="{box_w}" height="{box_h}" rx="6" ry="6" '
            f'fill="#F8FAFC" stroke="#1E3A8A" stroke-width="1.4"/>'
        )
        parts.append(
            f'<text x="{x + box_w // 2}" y="{y + box_h // 2 + 4}" font-size="11" '
            f'font-weight="600" fill="#0F172A" text-anchor="middle">{label}</text>'
        )

    parts.append("</svg>")
    return "".join(parts)


import html as _html_lib
import re as _re_mod
from markupsafe import Markup as _Markup

_RICH_MATH_SPLIT_RE = _re_mod.compile(
    r"(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\))"
)
_BOLD_MD_RE = _re_mod.compile(r"\*\*([^*\n]+?)\*\*")
_CODE_MD_RE = _re_mod.compile(r"`([^`\n]+?)`")


from app.services.llm.text_sanitizer import wrap_bare_latex


def _format_rich_text(value: str) -> _Markup:
    """Safely render markdown **bold**, `code`, and real/escaped line breaks outside KaTeX math."""
    if not value:
        return _Markup("")
    sanitized_val = wrap_bare_latex(str(value))
    parts = _RICH_MATH_SPLIT_RE.split(sanitized_val)
    out: list[str] = []
    for idx, part in enumerate(parts):
        if not part:
            continue
        if idx % 2 == 1:
            # Preserve math delimiters intact while sanitizing LaTeX quirks.
            out.append(_html_lib.escape(_sanitize_katex_latex(part)))
        else:
            normalized = part.replace("\\r\\n", "\n").replace("\\n", "\n")
            normalized = _re_mod.sub(r"\n{3,}", "\n\n", normalized)
            escaped = _html_lib.escape(normalized)
            escaped = _BOLD_MD_RE.sub(r"<strong>\1</strong>", escaped)
            escaped = _CODE_MD_RE.sub(
                r'<code style="background:#f1f5f9;color:#0f172a;padding:1px 4px;border-radius:3px;font-family:\'Consolas\',\'Courier New\',monospace;font-size:0.9em;">\1</code>',
                escaped,
            )
            escaped = escaped.replace("\n", "<br>")
            out.append(escaped)
    return _Markup("".join(out))


from app.services.renderers.visual_svg import (
    render_interactive_map_svg,
    render_visual_graph_svg,
)


def _build_jinja_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATES_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    env.filters["ensure_display_math"] = _ensure_display_math
    env.filters["ensure_inline_math"] = _ensure_inline_math
    env.filters["render_flowchart_svg"] = _render_flowchart_svg
    env.filters["render_visual_graph_svg"] = render_visual_graph_svg
    env.filters["render_interactive_map_svg"] = render_interactive_map_svg
    env.filters["format_rich_text"] = _format_rich_text
    return env


def _build_diagram_resolver(
    diagrams: list[DiagramAsset],
    diagram_file_map: dict[str, Path] | None,
):
    by_id: dict[str, DiagramAsset] = {d.diagram_id: d for d in diagrams}
    by_query: dict[str, DiagramAsset] = {
        d.search_query.strip().lower(): d for d in diagrams if d.search_query
    }

    def resolve_uri(ref: DiagramReference | None) -> str | None:
        if ref is None:
            return None
        asset: DiagramAsset | None = None
        if ref.pdf_diagram_id and ref.pdf_diagram_id in by_id:
            asset = by_id[ref.pdf_diagram_id]
        elif ref.web_search_query:
            asset = by_query.get(ref.web_search_query.strip().lower())

        if asset is None:
            return None

        if diagram_file_map and asset.diagram_id in diagram_file_map:
            p = diagram_file_map[asset.diagram_id]
            if p.exists():
                return p.resolve().as_uri()

        candidate = Path(asset.storage_path)
        if candidate.exists():
            return candidate.resolve().as_uri()

        return None

    return resolve_uri


def _katex_uris() -> tuple[str | None, str | None, str | None]:
    css = _KATEX_DIST_DIR / "katex.min.css"
    js = _KATEX_DIST_DIR / "katex.min.js"
    auto = _KATEX_DIST_DIR / "contrib" / "auto-render.min.js"
    if css.exists() and js.exists() and auto.exists():
        return css.resolve().as_uri(), js.resolve().as_uri(), auto.resolve().as_uri()
    return None, None, None


def _render_html_sync(
    *,
    html_path: Path,
    pdf_path: Path,
    output_dir: Path,
    is_cheat_sheet: bool,
) -> Path | None:
    """Run headless Chromium PDF/PNG rendering in a worker thread with its own event loop."""
    # Ensure worker threads on Windows use ProactorEventLoop so Chromium subprocesses spawn cleanly
    # even when the main Uvicorn `--reload` loop uses SelectorEventLoop.
    if hasattr(asyncio, "WindowsProactorEventLoopPolicy"):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    gc.collect()
    png_path: Path | None = None
    launch_args = [
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-dev-shm-usage",
        "--disable-gpu",
        "--disable-extensions",
        "--renderer-process-limit=1",
        "--js-flags=--max-old-space-size=256",
    ]
    if sys.platform.startswith("linux"):
        launch_args.extend(["--no-zygote", "--single-process"])
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=launch_args,
        )
        try:
            context = browser.new_context(
                viewport={"width": 794, "height": 1123}
                if is_cheat_sheet
                else {"width": 1024, "height": 1448},
                device_scale_factor=2 if is_cheat_sheet else 1,
            )
            page = context.new_page()
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            page.wait_for_function("() => window.__katexReady === true", timeout=15000)
            page.evaluate("() => document.fonts ? document.fonts.ready : Promise.resolve()")

            if is_cheat_sheet:
                page.pdf(
                    path=str(pdf_path),
                    width="794px",
                    height="1123px",
                    print_background=True,
                    margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"},
                )
                png_path = output_dir / "cheat_sheet_a4.png"
                page.screenshot(path=str(png_path), full_page=False)
            else:
                page.pdf(
                    path=str(pdf_path),
                    format="A4",
                    print_background=True,
                    prefer_css_page_size=True,
                )
        finally:
            browser.close()
    return png_path


async def render_pdf_and_png(
    payload: TopioRenderPayload,
    output_dir: Path,
    *,
    diagram_file_map: dict[str, Path] | None = None,
    logo_file_path: Path | None = None,
) -> RenderArtifacts:
    """Render validated TopioRenderPayload to A4 PDF (or 9:16 PDF + PNG for Cheat Sheets)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    theme = get_theme(payload.theme)
    env = _build_jinja_env()

    doc = payload.document
    if isinstance(doc, SchoolNotesDocument):
        template_name = "school_notes.html"
    elif isinstance(doc, CollegeNotesDocument):
        template_name = "college_notes.html"
    elif isinstance(doc, CbseQuestionPaperDocument):
        template_name = "cbse_paper.html"
    elif isinstance(doc, CheatSheetDocument):
        template_name = "cheat_sheet_9_16.html"
    elif isinstance(doc, AssignmentSolutionDocument):
        template_name = "assignment_solutions.html"
    else:
        raise ValueError(f"Unsupported document type: {type(doc)}")

    katex_css_uri, katex_js_uri, katex_autorender_uri = _katex_uris()
    logo_uri: str | None = None
    if payload.branding.enabled and payload.branding.include_logo:
        raw_data_url = (payload.branding.logo_data_url or "").strip()
        if re.match(r"^data:image/(?:png|jpeg|jpg|webp);base64,[A-Za-z0-9+/=]+$", raw_data_url):
            logo_uri = raw_data_url
        elif logo_file_path and logo_file_path.exists():
            logo_uri = logo_file_path.resolve().as_uri()
        elif payload.branding.logo_storage_path:
            lp = Path(payload.branding.logo_storage_path)
            if lp.exists():
                logo_uri = lp.resolve().as_uri()

    footer_left = (
        payload.branding.institute_name
        if payload.branding.enabled and payload.branding.institute_name
        else f"Topio · {payload.meta.subject}"
    )

    topio_logo_uri = _load_branding_data_uri("topio-logo.png")
    topio_t_watermark_uri = _load_branding_data_uri("topio-t-watermark.png")

    template = env.get_template(template_name)
    rendered_html = template.render(
        doc=doc,
        meta=payload.meta,
        theme=theme,
        branding=payload.branding,
        title=payload.meta.title,
        footer_left=footer_left,
        meta_right_label=f"{payload.meta.subject} | {payload.meta.language.value}",
        logo_uri=logo_uri,
        topio_logo_uri=topio_logo_uri,
        topio_t_watermark_uri=topio_t_watermark_uri,
        katex_css_uri=katex_css_uri,
        katex_js_uri=katex_js_uri,
        katex_autorender_uri=katex_autorender_uri,
        resolve_diagram_uri=_build_diagram_resolver(payload.diagrams, diagram_file_map),
    )

    html_path = output_dir / "render_source.html"
    html_path.write_text(rendered_html, encoding="utf-8")

    pdf_path = output_dir / "output.pdf"
    png_path = await asyncio.to_thread(
        _render_html_sync,
        html_path=html_path,
        pdf_path=pdf_path,
        output_dir=output_dir,
        is_cheat_sheet=isinstance(doc, CheatSheetDocument),
    )

    return RenderArtifacts(pdf_path=pdf_path, png_path=png_path)

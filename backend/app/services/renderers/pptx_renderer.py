"""python-pptx 16:9 Editable Slide Rendering Engine for School & College Notes.

Produces high-readability, Simple English exam-ready study decks styled for
fast student revision:
- Big, clear fonts (15-17pt body, 24-26pt headers, 13-14pt tables)
- Rounded content cards with `✓` exam-ready points and clean Unicode formulas
- Maximum diagram & native editable table coverage without text overlap
- Chapter Checklist, How to Score Full Marks, Worked Q&A cards, Common Mistakes,
  Summary / Final Revision Map, and Practice Q&A slides.
"""

from __future__ import annotations

from pathlib import Path
import math
from typing import Optional

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml
from pptx.util import Inches, Pt

from app.schemas.college_notes import CollegeNotesDocument, ComparisonTable
from app.schemas.common import DiagramAsset, DiagramReference, TableBlock
from app.schemas.envelope import TopioRenderPayload
from app.schemas.notes import SchoolNotesDocument
from app.services.renderers.equation_renderer import latex_to_readable_text, render_equation_png
from app.services.themes.registry import ThemeTokens, get_theme

_SLIDE_W = Inches(13.333)
_SLIDE_H = Inches(7.5)
_BRANDING_DIR = Path(__file__).parent / "assets" / "branding"
_TOPIO_LOGO_PATH = _BRANDING_DIR / "topio-logo.png"
_TOPIO_T_WATERMARK_PATH = _BRANDING_DIR / "topio-t-watermark.png"

_COMPLEX_MATH_TOKENS = ("\\frac", "\\int", "\\sum", "\\sqrt", "\\begin", "\\partial", "\\lim")


def _rgb(hex_color: str) -> RGBColor:
    cleaned = hex_color.lstrip("#")
    return RGBColor(int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


def _blend_light(hex_color: str, factor: float = 0.88) -> RGBColor:
    cleaned = hex_color.lstrip("#")
    r = int(cleaned[0:2], 16)
    g = int(cleaned[2:4], 16)
    b = int(cleaned[4:6], 16)
    nr = round(r + (255 - r) * factor)
    ng = round(g + (255 - g) * factor)
    nb = round(b + (255 - b) * factor)
    return RGBColor(nr, ng, nb)


def _apply_slide_background(slide, theme: ThemeTokens) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(theme.pptx_bg)
    if _TOPIO_T_WATERMARK_PATH.exists():
        try:
            slide.shapes.add_picture(
                str(_TOPIO_T_WATERMARK_PATH),
                Inches(4.86),
                Inches(1.95),
                height=Inches(3.6),
            )
        except Exception:
            pass
    if _TOPIO_LOGO_PATH.exists():
        try:
            slide.shapes.add_picture(
                str(_TOPIO_LOGO_PATH),
                Inches(0.45),
                Inches(0.13),
                height=Inches(0.28),
            )
        except Exception:
            pass


def _add_card_shape(
    slide,
    *,
    left: float,
    top: float,
    width: float,
    height: float,
    fill_rgb: RGBColor,
    border_rgb: RGBColor,
    radius_shape: int = MSO_SHAPE.ROUNDED_RECTANGLE,
):
    shape = slide.shapes.add_shape(
        radius_shape, Inches(left), Inches(top), Inches(width), Inches(height)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_rgb
    shape.line.color.rgb = border_rgb
    shape.line.width = Pt(1.0)
    try:
        shape.adjustments[0] = 0.03
    except Exception:
        pass
    return shape


def _clear_tf_margins(tf) -> None:
    """Remove default 0.1in/0.05in textbox padding so text indents align cleanly inside cards."""
    tf.margin_left = Inches(0)
    tf.margin_right = Inches(0)
    tf.margin_top = Inches(0)
    tf.margin_bottom = Inches(0)


def _apply_hanging_indent(paragraph, *, indent_in: float = 0.28) -> None:
    """Apply clean DrawingML hanging indentation so wrapped lines align beneath text start."""
    emu = int(indent_in * 914400)
    pPr = paragraph._p.get_or_add_pPr()
    pPr.set("marL", str(emu))
    pPr.set("indent", str(-emu))
    for old in pPr.findall(qn("a:tabLst")):
        pPr.remove(old)
    pPr.append(parse_xml(f'<a:tabLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:tab pos="{emu}"/></a:tabLst>'))


def _estimate_bullets_card_height(
    bullets: list[str],
    *,
    width: float,
    font_pt: int,
    has_title: bool,
    max_height: float,
    min_height: float = 2.0,
) -> float:
    """Compute a tight, practical card height around bullet text to avoid wasted vertical space."""
    chars_per_line = max(28, int((width - 0.65) * (10.5 if font_pt <= 15 else 9.2)))
    line_h_in = (font_pt / 72.0) * 1.32
    total_lines = 0
    count = 0
    for b in bullets[:8]:
        clean = latex_to_readable_text(b)
        if not clean:
            continue
        count += 1
        total_lines += max(1, math.ceil(len(clean) / chars_per_line))
    spacing_in = max(0, count - 1) * (0.10 if count <= 5 else 0.07)
    header_in = 0.36 if has_title else 0.0
    needed = 0.28 + header_in + total_lines * line_h_in + spacing_in + 0.14
    return round(min(max_height, max(min_height, needed)), 2)


def _add_header_bar(
    slide,
    title_text: str,
    subtitle_badge: str,
    theme: ThemeTokens,
    slide_num: Optional[int] = None,
) -> None:
    badge_left = 1.05 if _TOPIO_LOGO_PATH.exists() else 0.5
    badge_box = slide.shapes.add_textbox(
        Inches(badge_left), Inches(0.16), Inches(11.1 - (badge_left - 0.5)), Inches(0.28)
    )
    tf_b = badge_box.text_frame
    _clear_tf_margins(tf_b)
    tf_b.word_wrap = True
    p_b = tf_b.paragraphs[0]
    r_b = p_b.add_run()
    r_b.text = latex_to_readable_text(subtitle_badge).upper()
    r_b.font.size = Pt(10.5)
    r_b.font.bold = True
    r_b.font.color.rgb = _rgb(theme.pptx_secondary)

    if slide_num is not None:
        num_pill = _add_card_shape(
            slide,
            left=12.22,
            top=0.20,
            width=0.60,
            height=0.34,
            fill_rgb=_blend_light(theme.pptx_accent, 0.82),
            border_rgb=_rgb(theme.pptx_accent),
        )
        p_n = num_pill.text_frame.paragraphs[0]
        p_n.alignment = PP_ALIGN.CENTER
        r_n = p_n.add_run()
        r_n.text = f"{slide_num:02d}"
        r_n.font.size = Pt(11.5)
        r_n.font.bold = True
        r_n.font.color.rgb = _rgb(theme.pptx_accent)

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.46), Inches(11.5), Inches(0.56))
    tf_t = title_box.text_frame
    _clear_tf_margins(tf_t)
    tf_t.word_wrap = True
    p_t = tf_t.paragraphs[0]
    r_t = p_t.add_run()
    r_t.text = latex_to_readable_text(title_text)
    r_t.font.size = Pt(max(23, theme.pptx_title_font_pt))
    r_t.font.bold = True
    r_t.font.color.rgb = _rgb(theme.pptx_text)

    line = slide.shapes.add_shape(1, Inches(0.5), Inches(1.08), Inches(12.32), Inches(0.03))
    line.fill.solid()
    line.fill.fore_color.rgb = _rgb(theme.pptx_accent)
    line.line.fill.background()


def _add_bullets_card(
    slide,
    bullets: list[str],
    theme: ThemeTokens,
    *,
    left: float,
    top: float,
    width: float,
    height: float,
    font_pt: Optional[int] = None,
    prefix: str = "✓",
    card_title: Optional[str] = None,
    hug_content: bool = True,
) -> float:
    base_pt = font_pt or max(16, theme.pptx_body_font_pt)
    if len(bullets) >= 6:
        base_pt = min(base_pt, 15)

    actual_h = (
        _estimate_bullets_card_height(
            bullets,
            width=width,
            font_pt=base_pt,
            has_title=bool(card_title),
            max_height=height,
        )
        if hug_content
        else height
    )

    _add_card_shape(
        slide,
        left=left,
        top=top,
        width=width,
        height=actual_h,
        fill_rgb=_rgb(theme.pptx_card_bg),
        border_rgb=_rgb(theme.pptx_border),
    )

    inner_top = top + 0.14
    if card_title:
        hdr = slide.shapes.add_textbox(
            Inches(left + 0.22), Inches(inner_top), Inches(width - 0.44), Inches(0.32)
        )
        _clear_tf_margins(hdr.text_frame)
        p_h = hdr.text_frame.paragraphs[0]
        r_h = p_h.add_run()
        r_h.text = latex_to_readable_text(card_title).upper()
        r_h.font.size = Pt(11.5)
        r_h.font.bold = True
        r_h.font.color.rgb = _rgb(theme.pptx_accent)
        inner_top += 0.34

    box = slide.shapes.add_textbox(
        Inches(left + 0.22),
        Inches(inner_top),
        Inches(width - 0.44),
        Inches(max(0.5, actual_h - (inner_top - top) - 0.10)),
    )
    tf = box.text_frame
    _clear_tf_margins(tf)
    tf.word_wrap = True

    clean_prefix = prefix.strip()
    for idx, raw_text in enumerate(bullets[:8]):
        clean = latex_to_readable_text(raw_text)
        if not clean:
            continue
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(6 if len(bullets) <= 5 else 4)
        p.line_spacing = 1.18
        if clean.startswith(("✓", "☐", "•")):
            marker = clean[0]
            body = clean[1:].lstrip()
            _apply_hanging_indent(p, indent_in=0.26)
            r_pre = p.add_run()
            r_pre.text = f"{marker}\t"
            r_pre.font.size = Pt(base_pt)
            r_pre.font.bold = True
            r_pre.font.color.rgb = _rgb(theme.pptx_secondary)

            run = p.add_run()
            run.text = body
            run.font.size = Pt(base_pt)
            run.font.color.rgb = _rgb(theme.pptx_text)
        elif clean.startswith(("Q", "Ans:", "Problem:", "Given:", "Final Answer:")):
            _apply_hanging_indent(p, indent_in=0.18)
            run = p.add_run()
            run.text = clean
            run.font.size = Pt(base_pt)
            run.font.color.rgb = _rgb(theme.pptx_text)
        else:
            _apply_hanging_indent(p, indent_in=0.28)
            r_pre = p.add_run()
            r_pre.text = f"{clean_prefix}\t"
            r_pre.font.size = Pt(base_pt)
            r_pre.font.bold = True
            r_pre.font.color.rgb = _rgb(theme.pptx_secondary)

            run = p.add_run()
            run.text = clean
            run.font.size = Pt(base_pt)
            run.font.color.rgb = _rgb(theme.pptx_text)

    return actual_h


def _add_equation_card(
    slide,
    *,
    label: str,
    latex: str,
    eq_dir: Path,
    theme: ThemeTokens,
    left: float,
    top: float,
    width: float,
    height: float = 1.28,
) -> None:
    _add_card_shape(
        slide,
        left=left,
        top=top,
        width=width,
        height=height,
        fill_rgb=_blend_light(theme.pptx_accent, 0.90)
        if not theme.pptx_is_dark
        else _rgb(theme.pptx_card_bg),
        border_rgb=_rgb(theme.pptx_accent),
    )

    lbl_box = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.08), Inches(width - 0.36), Inches(0.28))
    p_l = lbl_box.text_frame.paragraphs[0]
    r_l = p_l.add_run()
    r_l.text = latex_to_readable_text(label or "Key Equation / Reaction").upper()
    r_l.font.size = Pt(11)
    r_l.font.bold = True
    r_l.font.color.rgb = _rgb(theme.pptx_accent)

    use_png = any(tok in (latex or "") for tok in _COMPLEX_MATH_TOKENS)
    if use_png:
        eq_png = render_equation_png(latex, eq_dir, text_color=theme.pptx_text)
        if eq_png:
            _add_picture_fitted(
                slide,
                eq_png,
                box_left=left + 0.18,
                box_top=top + 0.36,
                box_width=width - 0.36,
                box_height=max(0.5, height - 0.44),
            )
            return

    eq_box = slide.shapes.add_textbox(
        Inches(left + 0.18),
        Inches(top + 0.38),
        Inches(width - 0.36),
        Inches(max(0.5, height - 0.46)),
    )
    tf_e = eq_box.text_frame
    tf_e.word_wrap = True
    p_e = tf_e.paragraphs[0]
    p_e.alignment = PP_ALIGN.CENTER
    r_e = p_e.add_run()
    r_e.text = latex_to_readable_text(latex)
    r_e.font.size = Pt(17 if len(latex) < 65 else 15)
    r_e.font.bold = True
    r_e.font.color.rgb = _rgb(theme.pptx_text)


def _add_picture_fitted(
    slide,
    image_path: Path,
    *,
    box_left: float,
    box_top: float,
    box_width: float,
    box_height: float,
    caption: Optional[str] = None,
    theme: Optional[ThemeTokens] = None,
    with_card: bool = False,
) -> None:
    if not image_path.exists():
        return
    with Image.open(image_path) as img:
        img_w, img_h = img.size
    if img_w <= 0 or img_h <= 0:
        return

    if with_card and theme:
        _add_card_shape(
            slide,
            left=box_left,
            top=box_top,
            width=box_width,
            height=box_height,
            fill_rgb=RGBColor(255, 255, 255),
            border_rgb=_rgb(theme.pptx_border),
        )
        pad = 0.12
    else:
        pad = 0.0

    inner_w = max(0.5, box_width - pad * 2)
    inner_top = box_top + pad
    avail_h = max(0.5, box_height - pad * 2 - (0.48 if caption else 0.0))

    scale = min(inner_w / img_w, avail_h / img_h)
    draw_w = img_w * scale
    draw_h = img_h * scale
    offset_x = box_left + pad + (inner_w - draw_w) / 2.0
    offset_y = inner_top + (avail_h - draw_h) / 2.0

    slide.shapes.add_picture(
        str(image_path),
        Inches(offset_x),
        Inches(offset_y),
        width=Inches(draw_w),
        height=Inches(draw_h),
    )

    if caption and theme:
        cap_box = slide.shapes.add_textbox(
            Inches(box_left + 0.1),
            Inches(inner_top + avail_h + 0.04),
            Inches(box_width - 0.2),
            Inches(0.42),
        )
        tf = cap_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = latex_to_readable_text(caption)
        r.font.size = Pt(12)
        r.font.bold = True
        r.font.color.rgb = _rgb(theme.pptx_muted_text) if not theme.pptx_is_dark else RGBColor(51, 65, 85)


def _add_native_table(
    slide,
    headers: list[str],
    rows: list[list[str]],
    theme: ThemeTokens,
    *,
    left: float = 0.55,
    top: float = 1.4,
    width: float = 12.22,
    height: float = 5.4,
) -> None:
    if not headers or not rows:
        return
    num_rows = min(len(rows), 8) + 1
    num_cols = len(headers)
    row_h = min(height / num_rows, 0.78)

    table_shape = slide.shapes.add_table(
        num_rows, num_cols, Inches(left), Inches(top), Inches(width), Inches(row_h * num_rows)
    )
    table = table_shape.table
    alt_bg = _blend_light(theme.pptx_accent, 0.93) if not theme.pptx_is_dark else _rgb(theme.pptx_bg)

    for col_idx, h in enumerate(headers):
        cell = table.cell(0, col_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = _rgb(theme.pptx_accent)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = latex_to_readable_text(str(h))
        r.font.bold = True
        r.font.size = Pt(14)
        r.font.color.rgb = RGBColor(255, 255, 255)

    for r_idx, row_vals in enumerate(rows[:8], start=1):
        row_bg = _rgb(theme.pptx_card_bg) if r_idx % 2 == 1 else alt_bg
        for col_idx in range(num_cols):
            cell = table.cell(r_idx, col_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = row_bg
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = latex_to_readable_text(str(row_vals[col_idx])) if col_idx < len(row_vals) else ""
            r.font.size = Pt(13)
            r.font.bold = col_idx == 0
            r.font.color.rgb = _rgb(theme.pptx_text)


def _resolve_diagram_file(
    ref: DiagramReference | None,
    diagrams: list[DiagramAsset],
    diagram_file_map: dict[str, Path] | None,
) -> tuple[Path | None, str | None]:
    if ref is None:
        return None, None
    asset: DiagramAsset | None = None
    for d in diagrams:
        if ref.pdf_diagram_id and d.diagram_id == ref.pdf_diagram_id:
            asset = d
            break
        if (
            ref.web_search_query
            and d.search_query
            and d.search_query.strip().lower() == ref.web_search_query.strip().lower()
        ):
            asset = d
            break
    if asset is None:
        return None, None
    if diagram_file_map and asset.diagram_id in diagram_file_map:
        p = diagram_file_map[asset.diagram_id]
        if p.exists():
            return p, asset.diagram_id
    p = Path(asset.storage_path)
    return (p, asset.diagram_id) if p.exists() else (None, None)


def _resolve_asset_path(
    asset: DiagramAsset,
    diagram_file_map: dict[str, Path] | None,
) -> Path | None:
    if diagram_file_map and asset.diagram_id in diagram_file_map:
        p = diagram_file_map[asset.diagram_id]
        if p.exists():
            return p
    p = Path(asset.storage_path)
    return p if p.exists() else None


def _add_title_slide(
    prs: Presentation,
    title: str,
    subtitle: str,
    tags: list[str],
    payload: TopioRenderPayload,
    theme: ThemeTokens,
    logo_file_path: Path | None,
) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    _apply_slide_background(slide, theme)

    # Left vertical accent banner
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(0.28), _SLIDE_H)
    bar.fill.solid()
    bar.fill.fore_color.rgb = _rgb(theme.pptx_accent)
    bar.line.fill.background()

    if payload.branding.enabled and logo_file_path and logo_file_path.exists():
        _add_picture_fitted(
            slide, logo_file_path, box_left=0.75, box_top=0.55, box_width=2.1, box_height=1.0
        )

    if payload.branding.enabled and payload.branding.institute_name:
        inst_box = slide.shapes.add_textbox(Inches(0.75), Inches(1.65), Inches(11.6), Inches(0.45))
        p = inst_box.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = payload.branding.institute_name.upper()
        r.font.size = Pt(15)
        r.font.bold = True
        r.font.color.rgb = _rgb(theme.pptx_secondary)

    t_box = slide.shapes.add_textbox(Inches(0.75), Inches(2.25), Inches(11.8), Inches(1.9))
    tf = t_box.text_frame
    tf.word_wrap = True
    p_t = tf.paragraphs[0]
    r_t = p_t.add_run()
    r_t.text = latex_to_readable_text(title)
    r_t.font.size = Pt(38)
    r_t.font.bold = True
    r_t.font.color.rgb = _rgb(theme.pptx_text)

    s_box = slide.shapes.add_textbox(Inches(0.75), Inches(4.2), Inches(11.8), Inches(0.95))
    tf_s = s_box.text_frame
    tf_s.word_wrap = True
    p_s = tf_s.paragraphs[0]
    r_s = p_s.add_run()
    r_s.text = subtitle
    r_s.font.size = Pt(19)
    r_s.font.color.rgb = _rgb(theme.pptx_accent)

    # Bottom pill tags matching Demo PPT cover slide
    x_pos = 0.75
    for tag in tags[:4]:
        pill_w = min(3.2, max(1.9, len(tag) * 0.13 + 0.5))
        pill = _add_card_shape(
            slide,
            left=x_pos,
            top=5.55,
            width=pill_w,
            height=0.52,
            fill_rgb=_blend_light(theme.pptx_secondary, 0.85)
            if not theme.pptx_is_dark
            else _rgb(theme.pptx_card_bg),
            border_rgb=_rgb(theme.pptx_secondary),
        )
        p_g = pill.text_frame.paragraphs[0]
        p_g.alignment = PP_ALIGN.CENTER
        r_g = p_g.add_run()
        r_g.text = tag
        r_g.font.size = Pt(13)
        r_g.font.bold = True
        r_g.font.color.rgb = _rgb(theme.pptx_text)
        x_pos += pill_w + 0.22


def _add_qa_slides(
    prs: Presentation,
    *,
    qa_pairs: list[tuple[str, str, str]],
    header_title: str,
    header_badge: str,
    theme: ThemeTokens,
    start_slide_num: int,
    per_slide: int = 3,
    force_single_slide: bool = False,
) -> int:
    if not qa_pairs:
        return start_slide_num
    slide_num = start_slide_num
    chunks = [qa_pairs] if force_single_slide else [
        qa_pairs[i : i + per_slide] for i in range(0, len(qa_pairs), per_slide)
    ]

    for chunk in chunks:
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(slide, theme)
        _add_header_bar(slide, header_title, header_badge, theme, slide_num=slide_num)
        slide_num += 1

        card_gap = 0.16
        avail_h = 5.8
        n = len(chunk)
        card_h = min(1.85, (avail_h - card_gap * (n - 1)) / max(1, n))
        top_y = 1.35

        for q_label, q_text, a_text in chunk:
            _add_card_shape(
                slide,
                left=0.5,
                top=top_y,
                width=12.32,
                height=card_h,
                fill_rgb=_rgb(theme.pptx_card_bg),
                border_rgb=_rgb(theme.pptx_border),
            )
            tb = slide.shapes.add_textbox(
                Inches(0.72), Inches(top_y + 0.10), Inches(11.88), Inches(card_h - 0.18)
            )
            tf = tb.text_frame
            _clear_tf_margins(tf)
            tf.word_wrap = True
            p_q = tf.paragraphs[0]
            p_q.space_after = Pt(3)
            _apply_hanging_indent(p_q, indent_in=0.22)
            r_lbl = p_q.add_run()
            r_lbl.text = f"{q_label}: "
            r_lbl.font.size = Pt(14.5 if n <= 3 else 13)
            r_lbl.font.bold = True
            r_lbl.font.color.rgb = _rgb(theme.pptx_accent)

            r_qt = p_q.add_run()
            r_qt.text = latex_to_readable_text(q_text)
            r_qt.font.size = Pt(14.5 if n <= 3 else 13)
            r_qt.font.bold = True
            r_qt.font.color.rgb = _rgb(theme.pptx_text)

            if a_text:
                p_a = tf.add_paragraph()
                _apply_hanging_indent(p_a, indent_in=0.22)
                r_al = p_a.add_run()
                r_al.text = "Ans: "
                r_al.font.size = Pt(13.5 if n <= 3 else 12)
                r_al.font.bold = True
                r_al.font.color.rgb = _rgb(theme.pptx_secondary)

                r_at = p_a.add_run()
                r_at.text = latex_to_readable_text(a_text)
                r_at.font.size = Pt(13.5 if n <= 3 else 12)
                r_at.font.color.rgb = _rgb(theme.pptx_text)

            top_y += card_h + card_gap

    return slide_num


def _render_unused_diagrams_slides(
    prs: Presentation,
    *,
    payload: TopioRenderPayload,
    used_diag_ids: set[str],
    diagram_file_map: dict[str, Path] | None,
    theme: ThemeTokens,
    start_slide_num: int,
) -> int:
    remaining: list[tuple[Path, str]] = []
    for asset in payload.diagrams:
        if asset.diagram_id in used_diag_ids:
            continue
        p = _resolve_asset_path(asset, diagram_file_map)
        if p:
            remaining.append((p, asset.ocr_caption or f"Key Textbook Diagram (Page {asset.page_number or 1})"))

    if not remaining:
        return start_slide_num

    slide_num = start_slide_num
    for idx in range(0, len(remaining), 2):
        pair = remaining[idx : idx + 2]
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(slide, theme)
        _add_header_bar(
            slide,
            "Key Visual Diagrams & Setups",
            "Exam Diagram Quick-Check",
            theme,
            slide_num=slide_num,
        )
        slide_num += 1
        if len(pair) == 1:
            _add_picture_fitted(
                slide,
                pair[0][0],
                box_left=1.2,
                box_top=1.4,
                box_width=10.9,
                box_height=5.6,
                caption=pair[0][1],
                theme=theme,
                with_card=True,
            )
        else:
            _add_picture_fitted(
                slide,
                pair[0][0],
                box_left=0.55,
                box_top=1.4,
                box_width=5.95,
                box_height=5.6,
                caption=pair[0][1],
                theme=theme,
                with_card=True,
            )
            _add_picture_fitted(
                slide,
                pair[1][0],
                box_left=6.82,
                box_top=1.4,
                box_width=5.95,
                box_height=5.6,
                caption=pair[1][1],
                theme=theme,
                with_card=True,
            )
    return slide_num


def _render_school_deck(
    prs: Presentation,
    doc: SchoolNotesDocument,
    payload: TopioRenderPayload,
    theme: ThemeTokens,
    eq_dir: Path,
    diagram_file_map: dict[str, Path] | None,
    logo_file_path: Path | None,
) -> None:
    total_subtopics = sum(len(t.subtopics) for t in doc.topics)
    has_extra_tables_or_diags = any(
        len(sub.tables) > 0 or len(sub.diagrams) > 1
        for t in doc.topics
        for sub in t.subtopics
    )
    is_rich_chapter = total_subtopics >= 2 or has_extra_tables_or_diags

    _add_title_slide(
        prs,
        doc.chapter_title,
        f"CBSE Class {doc.class_level} · {doc.subject} · Simple English Exam-Ready Points",
        [
            "Simple English Points",
            "Exam-Ready Answers",
            "Diagrams & Tables",
            "Practice Q&As",
        ],
        payload,
        theme,
        logo_file_path,
    )

    slide_num = 2

    if is_rich_chapter:
        # Slide 2: Chapter Checklist (☐) matching Demo PPT
        chk_slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(chk_slide, theme)
        _add_header_bar(
            chk_slide,
            "Your Chapter Checklist",
            "Tick each topic only after you can explain & write its exam answer",
            theme,
            slide_num=slide_num,
        )
        slide_num += 1
        checklist_items = [
            f"☐  {t.topic_title} — {sub.subtopic_title}"
            for t in doc.topics
            for sub in t.subtopics
        ]
        mid = (len(checklist_items) + 1) // 2
        if checklist_items[mid:]:
            _add_bullets_card(
                chk_slide,
                checklist_items[:mid],
                theme,
                left=0.55,
                top=1.38,
                width=5.95,
                height=5.65,
                font_pt=15,
            )
            _add_bullets_card(
                chk_slide,
                checklist_items[mid:],
                theme,
                left=6.82,
                top=1.38,
                width=5.95,
                height=5.65,
                font_pt=15,
            )
        else:
            _add_bullets_card(
                chk_slide,
                checklist_items,
                theme,
                left=0.55,
                top=1.38,
                width=12.22,
                height=5.65,
                font_pt=16,
            )

        # Slide 3: How to Score Full Marks
        tips: list[str] = [
            "Learn the exact textbook definition first, then add 2 clear exam points.",
            "Write balanced equations/formulas cleanly with conditions, units, and labels.",
            "Draw neat, labeled diagrams wherever a setup, pathway, or structure is asked.",
            "For reason-based questions, always state the scientific cause — not just the final fact.",
        ]
        for obj in doc.learning_objectives[:2]:
            tips.append(f"Goal: {obj}")
        score_slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(score_slide, theme)
        _add_header_bar(
            score_slide,
            "How to Score Full Marks in Exams",
            "NCERT + Board Exam Strategy",
            theme,
            slide_num=slide_num,
        )
        slide_num += 1
        _add_bullets_card(
            score_slide,
            tips,
            theme,
            left=0.55,
            top=1.38,
            width=12.22,
            height=5.6,
            font_pt=17,
        )

    # Main exam-writable Simple English points (NO Hinglish story, NO crammed Check Q on rich decks)
    used_diag_ids: set[str] = set()
    common_warnings: list[str] = []
    synthesized_rows: list[list[str]] = []
    collected_formulas: list[tuple[str, str, str]] = []
    subtopic_qas: list[tuple[str, str, str]] = []
    rapid_quiz_items: list[tuple[str, str, str]] = []

    for topic in doc.topics:
        for sub in topic.subtopics:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            _apply_slide_background(slide, theme)
            _add_header_bar(
                slide,
                sub.slide_hint_title or sub.subtopic_title,
                f"{topic.topic_title} · Simple English Exam Points",
                theme,
                slide_num=slide_num if is_rich_chapter else None,
            )
            slide_num += 1

            sub_diags: list[tuple[Path, str]] = []
            for dref in sub.diagrams:
                dpath, did = _resolve_diagram_file(dref, payload.diagrams, diagram_file_map)
                if dpath and did:
                    used_diag_ids.add(did)
                    sub_diags.append((dpath, dref.caption))

            bullets: list[str] = list(sub.core_concepts[:5])
            for c in sub.callouts:
                if c.callout_type == "warning":
                    common_warnings.append(f"{sub.subtopic_title}: {c.body}")
                elif c.callout_type == "definition" and len(bullets) < 6:
                    bullets.insert(0, f"{c.title}: {c.body}")
                elif c.callout_type == "exam_tip" and len(bullets) < 6:
                    bullets.append(f"Exam Tip: {c.body}")

            # On single-subtopic minimal decks keep inline Check Q to match exact 5-slide pacing;
            # on full rich chapters put Q&As on dedicated Practice Slides so Concept slides stay clean & big-font.
            if not is_rich_chapter and sub.subtopic_questions and len(bullets) < 6:
                q0 = sub.subtopic_questions[0]
                bullets.append(
                    f"Q ({q0.marks}M): {q0.question_text}  Ans: {q0.answer_text}"
                )
            else:
                for sq in sub.subtopic_questions:
                    subtopic_qas.append((f"{sub.subtopic_title} [{sq.marks}M]", sq.question_text, sq.answer_text))
                    if sq.marks <= 2 and len(rapid_quiz_items) < 4:
                        rapid_quiz_items.append((f"Q{len(rapid_quiz_items) + 1}", sq.question_text, sq.answer_text))

            if not bullets:
                bullets = [sub.beginner_explanation]

            has_formula = bool(sub.formulas)
            max_bullet_h = 4.35 if has_formula else 5.85
            bullet_w = 7.35 if sub_diags else 12.32

            used_h = _add_bullets_card(
                slide,
                bullets,
                theme,
                left=0.5,
                top=1.24,
                width=bullet_w,
                height=max_bullet_h,
                font_pt=17 if is_rich_chapter else theme.pptx_body_font_pt,
                hug_content=not bool(sub_diags),
            )

            if sub_diags:
                _add_picture_fitted(
                    slide,
                    sub_diags[0][0],
                    box_left=8.05,
                    box_top=1.24,
                    box_width=4.77,
                    box_height=max_bullet_h,
                    caption=sub_diags[0][1],
                    theme=theme,
                    with_card=True,
                )

            if has_formula:
                f0 = sub.formulas[0]
                eq_top = min(5.78, 1.24 + (used_h if not sub_diags else max_bullet_h) + 0.16)
                _add_equation_card(
                    slide,
                    label=f0.label,
                    latex=f0.latex,
                    eq_dir=eq_dir,
                    theme=theme,
                    left=0.5,
                    top=eq_top,
                    width=12.32 if not sub_diags else 7.35,
                    height=1.24,
                )
                for fb in sub.formulas:
                    var_txt = "; ".join(f"{v.symbol_latex}: {v.meaning}" for v in fb.variables[:3])
                    collected_formulas.append((fb.label, fb.latex, var_txt or sub.subtopic_title))

            formula_txt = latex_to_readable_text(sub.formulas[0].latex) if sub.formulas else (
                sub.exam_keywords[0] if sub.exam_keywords else "-"
            )
            key_pt = latex_to_readable_text(sub.core_concepts[0]) if sub.core_concepts else "-"
            synthesized_rows.append([sub.subtopic_title, key_pt[:95], formula_txt[:55]])

            # Worked Numerical / Activity Example Slides (rich chapters)
            if is_rich_chapter and sub.worked_examples:
                for we in sub.worked_examples[:2]:
                    we_slide = prs.slides.add_slide(prs.slide_layouts[6])
                    _apply_slide_background(we_slide, theme)
                    _add_header_bar(
                        we_slide,
                        f"Solved Example: {sub.subtopic_title}",
                        "Step-by-Step Board Exam Solution",
                        theme,
                        slide_num=slide_num,
                    )
                    slide_num += 1
                    we_bullets = [f"Problem: {we.problem_statement}"]
                    if we.given_data:
                        we_bullets.append(f"Given: {', '.join(we.given_data)}")
                    we_bullets.extend(we.solution_steps[:4])
                    we_bullets.append(f"Final Answer: {we.final_answer}")
                    _add_bullets_card(
                        we_slide,
                        we_bullets,
                        theme,
                        left=0.55,
                        top=1.35,
                        width=12.22,
                        height=5.65,
                        font_pt=16,
                    )

            for tbl in sub.tables:
                t_slide = prs.slides.add_slide(prs.slide_layouts[6])
                _apply_slide_background(t_slide, theme)
                _add_header_bar(
                    t_slide,
                    tbl.caption,
                    f"{sub.subtopic_title} · Reference Table",
                    theme,
                    slide_num=slide_num if is_rich_chapter else None,
                )
                slide_num += 1
                _add_native_table(t_slide, tbl.headers, tbl.rows, theme)

            for extra_d_path, extra_d_cap in sub_diags[1:]:
                d_slide = prs.slides.add_slide(prs.slide_layouts[6])
                _apply_slide_background(d_slide, theme)
                _add_header_bar(
                    d_slide,
                    extra_d_cap or sub.subtopic_title,
                    f"{sub.subtopic_title} · Key Diagram",
                    theme,
                    slide_num=slide_num if is_rich_chapter else None,
                )
                slide_num += 1
                _add_picture_fitted(
                    d_slide,
                    extra_d_path,
                    box_left=1.1,
                    box_top=1.4,
                    box_width=11.1,
                    box_height=5.6,
                    caption=extra_d_cap,
                    theme=theme,
                    with_card=True,
                )

    if is_rich_chapter:
        # Reaction / Formula Bank Slides matching Demo PPT (4 reactions/equations per slide)
        if collected_formulas:
            for chunk_start in range(0, len(collected_formulas), 4):
                f_chunk = collected_formulas[chunk_start : chunk_start + 4]
                f_slide = prs.slides.add_slide(prs.slide_layouts[6])
                _apply_slide_background(f_slide, theme)
                _add_header_bar(
                    f_slide,
                    "All Key Equations & Reaction Bank",
                    "Learn Every Balanced Reaction & Formula cleanly",
                    theme,
                    slide_num=slide_num,
                )
                slide_num += 1
                row_h = 1.32
                for idx_f, (flbl, flatex, fnote) in enumerate(f_chunk):
                    _add_equation_card(
                        f_slide,
                        label=f"{flbl} — {fnote}",
                        latex=flatex,
                        eq_dir=eq_dir,
                        theme=theme,
                        left=0.55,
                        top=1.35 + idx_f * (row_h + 0.14),
                        width=12.22,
                        height=row_h,
                    )

        slide_num = _render_unused_diagrams_slides(
            prs,
            payload=payload,
            used_diag_ids=used_diag_ids,
            diagram_file_map=diagram_file_map,
            theme=theme,
            start_slide_num=slide_num,
        )

        has_any_table = any(sub.tables for t in doc.topics for sub in t.subtopics)
        if not has_any_table and synthesized_rows:
            ref_slide = prs.slides.add_slide(prs.slide_layouts[6])
            _apply_slide_background(ref_slide, theme)
            _add_header_bar(
                ref_slide,
                f"{doc.chapter_title} — Quick Revision Table",
                "Key Points & Equations at a Glance",
                theme,
                slide_num=slide_num,
            )
            slide_num += 1
            _add_native_table(
                ref_slide,
                ["Topic", "Exam-Ready Core Point", "Key Formula / Keyword"],
                synthesized_rows[:7],
                theme,
            )

        # Quick Concept-Check Q&A Practice Slides
        if subtopic_qas:
            slide_num = _add_qa_slides(
                prs,
                qa_pairs=subtopic_qas[:6],
                header_title="Concept Check Practice (With Exam Answers)",
                header_badge="NCERT + Board Practice · Try Answering Before Reading the Answer",
                theme=theme,
                start_slide_num=slide_num,
                per_slide=3,
            )

    # Mandatory 2-3 Summary / Final Revision Map Slides
    for idx, sum_slide in enumerate(doc.summary_slides, start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(slide, theme)
        _add_header_bar(
            slide,
            sum_slide.slide_title,
            f"Final Revision Map ({idx}/{len(doc.summary_slides)})",
            theme,
            slide_num=slide_num if is_rich_chapter else None,
        )
        slide_num += 1
        used_h = _add_bullets_card(
            slide,
            sum_slide.bullet_points,
            theme,
            left=0.5,
            top=1.24,
            width=12.32,
            height=4.3 if sum_slide.must_remember_formula_latex else 5.85,
            font_pt=16,
        )
        if sum_slide.must_remember_formula_latex:
            _add_equation_card(
                slide,
                label="Must-Remember Formula / Equation",
                latex=sum_slide.must_remember_formula_latex,
                eq_dir=eq_dir,
                theme=theme,
                left=0.5,
                top=min(5.75, 1.24 + used_h + 0.16),
                width=12.32,
                height=1.24,
            )

    if is_rich_chapter and common_warnings:
        warn_slide = prs.slides.add_slide(prs.slide_layouts[6])
        _apply_slide_background(warn_slide, theme)
        _add_header_bar(
            warn_slide,
            "Common Mistakes That Lose Marks",
            "Exam Traps to Avoid",
            theme,
            slide_num=slide_num,
        )
        slide_num += 1
        _add_bullets_card(
            warn_slide,
            common_warnings[:6],
            theme,
            left=0.55,
            top=1.38,
            width=12.22,
            height=5.6,
            font_pt=16,
            prefix="✗  Avoid: ",
        )

    # Mixed Practice Q&As (Question + Model Answer!)
    qa_pairs = [
        (f"Q{pq.q_no} [{pq.marks}M]", pq.question_text, pq.model_answer)
        for pq in doc.mixed_practice_questions[:9]
    ]
    slide_num = _add_qa_slides(
        prs,
        qa_pairs=qa_pairs,
        header_title="Mixed Practice Questions (With Exam Answers)",
        header_badge="Exam Practice · Try Answering Before Reading the Key",
        theme=theme,
        start_slide_num=slide_num if is_rich_chapter else 1,
        per_slide=3,
        force_single_slide=not is_rich_chapter,
    )

    # Quick 30-Second Rapid Recall Quiz (matching Demo PPT Slide 45!)
    if is_rich_chapter and rapid_quiz_items:
        _add_qa_slides(
            prs,
            qa_pairs=rapid_quiz_items[:4],
            header_title="Quick Quiz — Can You Answer in 30 Seconds?",
            header_badge="Rapid Recall · Exam Warm-Up",
            theme=theme,
            start_slide_num=slide_num,
            per_slide=4,
            force_single_slide=True,
        )


def _render_college_deck(
    prs: Presentation,
    doc: CollegeNotesDocument,
    payload: TopioRenderPayload,
    theme: ThemeTokens,
    eq_dir: Path,
    diagram_file_map: dict[str, Path] | None,
    logo_file_path: Path | None,
) -> None:
    is_rich_college = len(doc.topics) >= 2 or any(t.comparison_tables for t in doc.topics)

    _add_title_slide(
        prs,
        doc.module_metadata.unit_title,
        f"College / B.Tech · {doc.module_metadata.subject_domain} · Simple English Exam-Ready Points",
        [
            "Syllabus Grounded",
            "Exam Answers & Derivations",
            "Diagrams & Tables",
            "Important Questions",
        ],
        payload,
        theme,
        logo_file_path,
    )

    # Syllabus Check-Sheet Slide
    chk_slide = prs.slides.add_slide(prs.slide_layouts[6])
    _apply_slide_background(chk_slide, theme)
    _add_header_bar(
        chk_slide,
        "Syllabus Check-Sheet (Topic Tracker)",
        doc.module_metadata.subject_domain,
        theme,
        slide_num=2 if is_rich_college else None,
    )
    _add_native_table(
        chk_slide,
        ["ID", "Topic", "Sub-Topic", "Scope", "Priority"],
        [
            [item.item_id, item.topic_name, item.subtopic_name, item.scope_size, item.exam_priority]
            for item in doc.syllabus_check_sheet
        ],
        theme,
    )

    slide_num = 3
    used_diag_ids: set[str] = set()

    for topic in doc.topics:
        tables_by_id: dict[str, ComparisonTable] = {t.table_id: t for t in topic.comparison_tables}
        rendered_table_ids: set[str] = set()
        for s_spec in topic.ppt_slides:
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            _apply_slide_background(slide, theme)
            _add_header_bar(
                slide,
                s_spec.slide_title,
                f"{topic.topic_id}: {topic.topic_title} ({s_spec.slide_layout})",
                theme,
                slide_num=slide_num if is_rich_college else None,
            )
            slide_num += 1

            if s_spec.table_id_ref and s_spec.table_id_ref in tables_by_id:
                tbl = tables_by_id[s_spec.table_id_ref]
                rendered_table_ids.add(tbl.table_id)
                _add_native_table(
                    slide,
                    tbl.column_headers,
                    [[r.parameter, *r.values] for r in tbl.rows],
                    theme,
                )
                continue

            diag_ref = s_spec.diagram or topic.diagram
            diag_path, did = _resolve_diagram_file(diag_ref, payload.diagrams, diagram_file_map)
            if did:
                used_diag_ids.add(did)
            diag_caption = diag_ref.caption if diag_ref else None

            has_eq = bool(s_spec.featured_equation_latex)
            max_bullet_h = 4.35 if has_eq else 5.85
            bullet_w = 7.35 if diag_path else 12.32

            used_h = _add_bullets_card(
                slide,
                s_spec.bullets,
                theme,
                left=0.5,
                top=1.24,
                width=bullet_w,
                height=max_bullet_h,
                font_pt=16 if is_rich_college else theme.pptx_body_font_pt,
                hug_content=not bool(diag_path),
            )

            if diag_path:
                _add_picture_fitted(
                    slide,
                    diag_path,
                    box_left=8.05,
                    box_top=1.24,
                    box_width=4.77,
                    box_height=max_bullet_h,
                    caption=diag_caption,
                    theme=theme,
                    with_card=True,
                )

            if has_eq and s_spec.featured_equation_latex:
                eq_top = min(5.78, 1.24 + (used_h if not diag_path else max_bullet_h) + 0.16)
                _add_equation_card(
                    slide,
                    label="Featured Equation / Derivation Step",
                    latex=s_spec.featured_equation_latex,
                    eq_dir=eq_dir,
                    theme=theme,
                    left=0.5,
                    top=eq_top,
                    width=12.32 if not diag_path else 7.35,
                    height=1.24,
                )

        # Ensure any comparison_tables not explicitly referenced by ppt_slides still render!
        if is_rich_college:
            for tbl in topic.comparison_tables:
                if tbl.table_id in rendered_table_ids:
                    continue
                t_slide = prs.slides.add_slide(prs.slide_layouts[6])
                _apply_slide_background(t_slide, theme)
                _add_header_bar(
                    t_slide,
                    tbl.table_title,
                    f"{topic.topic_title} · Comparison Table",
                    theme,
                    slide_num=slide_num,
                )
                slide_num += 1
                _add_native_table(
                    t_slide,
                    tbl.column_headers,
                    [[r.parameter, *r.values] for r in tbl.rows],
                    theme,
                )

            for ce in topic.code_examples:
                c_slide = prs.slides.add_slide(prs.slide_layouts[6])
                _apply_slide_background(c_slide, theme)
                _add_header_bar(
                    c_slide,
                    f"{ce.code_id}: {ce.title}",
                    f"{topic.topic_title} · {ce.language} Walkthrough",
                    theme,
                    slide_num=slide_num,
                )
                slide_num += 1
                _add_card_shape(
                    c_slide,
                    left=0.5,
                    top=1.35,
                    width=6.15,
                    height=5.65,
                    fill_rgb=RGBColor(0x0F, 0x17, 0x2A),
                    border_rgb=_rgb(theme.pptx_border),
                )
                code_tb = c_slide.shapes.add_textbox(
                    Inches(0.68), Inches(1.50), Inches(5.79), Inches(5.35)
                )
                code_tf = code_tb.text_frame
                _clear_tf_margins(code_tf)
                code_tf.word_wrap = True
                code_lines = ce.code.splitlines()[:22]
                for c_idx, c_line in enumerate(code_lines):
                    cp = code_tf.paragraphs[0] if c_idx == 0 else code_tf.add_paragraph()
                    cp.space_after = Pt(2)
                    cr = cp.add_run()
                    cr.text = c_line
                    cr.font.name = "Consolas"
                    cr.font.size = Pt(11 if len(code_lines) > 14 else 12.5)
                    cr.font.color.rgb = RGBColor(0xF8, 0xFA, 0xFC)

                walk_bullets: list[str] = []
                if ce.prerequisite_terms:
                    prereq_str = ", ".join(
                        f"{pt.term}: {pt.simple_meaning}" for pt in ce.prerequisite_terms[:2]
                    )
                    walk_bullets.append(f"Terms: {prereq_str}")
                for le in ce.line_by_line_explanation[:4]:
                    walk_bullets.append(f"{le.line_or_part} -> {le.simple_explanation}")
                walk_bullets.append(f"Dry Run: {ce.dry_run_trace}")
                walk_bullets.append(f"I/O: {ce.sample_input_output}")
                _add_bullets_card(
                    c_slide,
                    walk_bullets,
                    theme,
                    left=6.82,
                    top=1.35,
                    width=6.01,
                    height=5.65,
                    font_pt=12,
                    prefix="→",
                    card_title="Line-by-Line & Dry Run",
                    hug_content=True,
                )

            if topic.practice_questions:
                topic_qa = [
                    (
                        f"Q{idx + 1} [{pq.difficulty}]",
                        pq.question_text_latex,
                        pq.model_answer_latex,
                    )
                    for idx, pq in enumerate(topic.practice_questions[:6])
                ]
                slide_num = _add_qa_slides(
                    prs,
                    qa_pairs=topic_qa,
                    header_title=f"{topic.topic_id}: Practice Q&A (Basic → Hard)",
                    header_badge=f"{topic.topic_title} · Solved Questions",
                    theme=theme,
                    start_slide_num=slide_num,
                    per_slide=3,
                    force_single_slide=False,
                )

    if is_rich_college:
        slide_num = _render_unused_diagrams_slides(
            prs,
            payload=payload,
            used_diag_ids=used_diag_ids,
            diagram_file_map=diagram_file_map,
            theme=theme,
            start_slide_num=slide_num,
        )

    qa_pairs = [
        (
            f"Q{uq.question_number} [{uq.marks}M · {uq.expected_length_pages}]",
            uq.question_text_latex,
            "; ".join(uq.answer_structure_hints[:3]),
        )
        for uq in doc.possible_university_exam_questions[:9]
    ]
    _add_qa_slides(
        prs,
        qa_pairs=qa_pairs,
        header_title="Important University Exam Questions (5–7 Marks)",
        header_badge="Exam Prep · Structured Answer Checklists",
        theme=theme,
        start_slide_num=slide_num,
        per_slide=3,
        force_single_slide=not is_rich_college,
    )


def render_pptx(
    payload: TopioRenderPayload,
    output_dir: Path,
    *,
    diagram_file_map: dict[str, Path] | None = None,
    logo_file_path: Path | None = None,
) -> Path:
    """Render SchoolNotesDocument or CollegeNotesDocument into a 16:9 editable .pptx deck."""
    doc = payload.document
    if not isinstance(doc, (SchoolNotesDocument, CollegeNotesDocument)):
        raise ValueError("PPTX export is supported only for School Notes and College Notes.")

    output_dir.mkdir(parents=True, exist_ok=True)
    eq_dir = output_dir / "eq_cache"
    theme = get_theme(payload.theme)

    prs = Presentation()
    prs.slide_width = _SLIDE_W
    prs.slide_height = _SLIDE_H

    if isinstance(doc, SchoolNotesDocument):
        _render_school_deck(prs, doc, payload, theme, eq_dir, diagram_file_map, logo_file_path)
    else:
        _render_college_deck(prs, doc, payload, theme, eq_dir, diagram_file_map, logo_file_path)

    out_path = output_dir / "presentation.pptx"
    prs.save(str(out_path))
    return out_path

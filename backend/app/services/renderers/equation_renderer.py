"""LaTeX Equation-to-PNG & Readable Math-Text helpers for python-pptx."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from PIL import Image

_TEXT_MACRO_RE = re.compile(r"\\(?:text|textbf|textit|mathrm)\{([^{}]*)\}")
_XRIGHTARROW_RE = re.compile(r"\\xrightarrow(?:\[([^\]]*)\])?\{([^{}]*)\}")
_XLEFTARROW_RE = re.compile(r"\\xleftarrow(?:\[([^\]]*)\])?\{([^{}]*)\}")
_FRAC_RE = re.compile(r"\\frac\{([^{}]+)\}\{([^{}]+)\}")
_SQRT_RE = re.compile(r"\\sqrt\{([^{}]+)\}")
_INLINE_DOLLAR_RE = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.DOTALL)

_SUBSCRIPT_MAP = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")
_SUPERSCRIPT_MAP = str.maketrans("0123456789+-=()", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾")


def _restore_escaped_control_chars(raw: str) -> str:
    """Recover accidental control chars when JSON backslashes (`\\t`, `\\f`, `\\r`) were unescaped."""
    return (
        (raw or "")
        .replace("\t", "\\t")
        .replace("\x0c", "\\f")
        .replace("\r", "\\r")
        .replace("\x08", "\\b")
    )


def latex_to_readable_text(raw: str) -> str:
    """Convert inline `$...$` / chemical LaTeX into crisp Unicode for PowerPoint textboxes."""
    s = _restore_escaped_control_chars(raw).strip()
    if not s:
        return ""

    # Unwrap $...$ / $$...$$ cleanly while converting inner commands
    def _clean_math(expr: str) -> str:
        t = _XRIGHTARROW_RE.sub(
            lambda m: f" →({m.group(2)}" + (f", {m.group(1)}" if m.group(1) else "") + ")→ ",
            expr,
        )
        t = _XLEFTARROW_RE.sub(
            lambda m: f" ←({m.group(2)})← ",
            t,
        )
        for _ in range(3):
            t = _TEXT_MACRO_RE.sub(lambda m: m.group(1), t)
            t = _FRAC_RE.sub(lambda m: f"({m.group(1)})/({m.group(2)})", t)
            t = _SQRT_RE.sub(lambda m: f"√({m.group(1)})", t)
        t = (
            t.replace("\\leftrightarrow", "↔")
            .replace("\\Leftrightarrow", "⇔")
            .replace("\\Rightarrow", "⇒")
            .replace("\\rightarrow", "→")
            .replace("\\leftarrow", "←")
            .replace("\\uparrow", "↑")
            .replace("\\downarrow", "↓")
            .replace("\\implies", "⇒")
            .replace("\\iff", "⇔")
            .replace("\\to", "→")
            .replace("\\times", "×")
            .replace("\\cdot", "·")
            .replace("\\approx", "≈")
            .replace("\\neq", "≠")
            .replace("\\leq", "≤")
            .replace("\\geq", "≥")
            .replace("\\degree", "°")
            .replace("\\Delta", "Δ")
            .replace("\\alpha", "α")
            .replace("\\beta", "β")
            .replace("\\gamma", "γ")
            .replace("\\theta", "θ")
            .replace("\\lambda", "λ")
            .replace("\\omega", "ω")
            .replace("\\pi", "π")
            .replace("\\pm", "±")
            .replace("\\,", " ")
            .replace("\\ ", " ")
            .replace("\\&", "&")
        )
        t = re.sub(r"_\{([0-9+\-=()]+)\}", lambda m: m.group(1).translate(_SUBSCRIPT_MAP), t)
        t = re.sub(r"_([0-9])", lambda m: m.group(1).translate(_SUBSCRIPT_MAP), t)
        t = re.sub(r"\^\{([0-9+\-=()]+)\}", lambda m: m.group(1).translate(_SUPERSCRIPT_MAP), t)
        t = re.sub(r"\^([0-9+\-])", lambda m: m.group(1).translate(_SUPERSCRIPT_MAP), t)
        t = t.replace("{", "").replace("}", "")
        return re.sub(r"\s+", " ", t).strip()

    if "$" in s:
        s = _INLINE_DOLLAR_RE.sub(
            lambda m: _clean_math(m.group(1) if m.group(1) is not None else m.group(2)),
            s,
        )
    if "\\" in s or "_{" in s or "^{" in s:
        s = _clean_math(s)
    return s


def _normalize_latex_for_mathtext(raw_latex: str) -> str:
    s = _restore_escaped_control_chars(raw_latex).strip()
    if s.startswith("$$") and s.endswith("$$") and len(s) >= 4:
        s = s[2:-2].strip()
    elif s.startswith("$") and s.endswith("$") and len(s) >= 2:
        s = s[1:-1].strip()

    # Matplotlib mathtext does NOT support \xrightarrow or spaces inside \text{...}.
    def _spaced_mathrm(m: re.Match[str]) -> str:
        inner = m.group(1).strip().replace(" ", r"\ ")
        return r"\mathrm{" + inner + "}"

    s = _XRIGHTARROW_RE.sub(
        lambda m: r"\stackrel{\mathrm{"
        + (m.group(2) or "").strip().replace(" ", r"\ ")
        + r"}}{\longrightarrow}",
        s,
    )
    s = _XLEFTARROW_RE.sub(
        lambda m: r"\stackrel{\mathrm{"
        + (m.group(2) or "").strip().replace(" ", r"\ ")
        + r"}}{\longleftarrow}",
        s,
    )
    s = _TEXT_MACRO_RE.sub(_spaced_mathrm, s)
    s = s.replace("\\implies", "\\Rightarrow")
    s = s.replace("\\iff", "\\Leftrightarrow")
    s = s.replace("\\,", "\\ ")
    s = s.replace("\\&", "&")
    return s


def render_equation_png(
    latex: str,
    output_dir: Path,
    *,
    text_color: str = "#0F172A",
    font_size: int = 18,
    dpi: int = 240,
) -> Path | None:
    """Render a LaTeX equation into a cropped transparent PNG for PPTX embedding."""
    cleaned = _normalize_latex_for_mathtext(latex)
    if not cleaned:
        return None

    output_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(f"{cleaned}|{text_color}|{font_size}|v2".encode("utf-8")).hexdigest()[:16]
    out_path = output_dir / f"eq_{key}.png"
    if out_path.exists():
        return out_path

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(8.4, 1.4), dpi=dpi)
    fig.patch.set_alpha(0.0)
    try:
        ax = fig.add_axes([0, 0, 1, 1])
        ax.axis("off")
        ax.patch.set_alpha(0.0)
        try:
            ax.text(
                0.5,
                0.5,
                f"${cleaned}$",
                fontsize=font_size,
                color=text_color,
                ha="center",
                va="center",
            )
            fig.canvas.draw()
        except Exception:
            ax.clear()
            ax.axis("off")
            readable = latex_to_readable_text(latex)
            ax.text(
                0.5,
                0.5,
                readable,
                fontsize=max(13, font_size - 1),
                fontweight="bold",
                color=text_color,
                ha="center",
                va="center",
                family="sans-serif",
            )
            fig.canvas.draw()

        tmp_raw = output_dir / f"_raw_{key}.png"
        fig.savefig(tmp_raw, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.08)

        with Image.open(tmp_raw) as img:
            bbox = img.getbbox()
            cropped = img.crop(bbox) if bbox else img.copy()
            cropped.save(out_path, format="PNG")
        tmp_raw.unlink(missing_ok=True)
        return out_path
    finally:
        plt.close(fig)

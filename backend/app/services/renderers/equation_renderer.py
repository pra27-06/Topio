"""LaTeX Equation-to-PNG helper for python-pptx using matplotlib.mathtext."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

_TEXT_MACRO_RE = re.compile(r"\\text\{([^}]*)\}")
_TEXTBF_MACRO_RE = re.compile(r"\\textbf\{([^}]*)\}")


def _normalize_latex_for_mathtext(raw_latex: str) -> str:
    s = raw_latex.strip()
    if s.startswith("$$") and s.endswith("$$") and len(s) >= 4:
        s = s[2:-2].strip()
    elif s.startswith("$") and s.endswith("$") and len(s) >= 2:
        s = s[1:-1].strip()

    s = _TEXT_MACRO_RE.sub(r"\\mathrm{\1}", s)
    s = _TEXTBF_MACRO_RE.sub(r"\\mathbf{\1}", s)
    s = s.replace("\\implies", "\\Rightarrow")
    s = s.replace("\\iff", "\\Leftrightarrow")
    s = s.replace("\\,", "\\ ")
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
    key = hashlib.sha256(f"{cleaned}|{text_color}|{font_size}".encode("utf-8")).hexdigest()[:16]
    out_path = output_dir / f"eq_{key}.png"
    if out_path.exists():
        return out_path

    fig = plt.figure(figsize=(8.0, 1.4), dpi=dpi)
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
            ax.text(
                0.5,
                0.5,
                cleaned,
                fontsize=max(12, font_size - 2),
                color=text_color,
                ha="center",
                va="center",
                family="monospace",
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

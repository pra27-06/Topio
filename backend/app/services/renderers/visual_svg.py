"""Deterministic vector SVG renderers for `VisualGraphSpec` and `InteractiveMapSpec` in printable PDFs."""

from __future__ import annotations

import html
import json
import math
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from markupsafe import Markup

from app.schemas.common import InteractiveMapSpec, VisualGraphSpec

_GEO_PATH = Path(__file__).resolve().parent / "assets" / "geo_outlines.json"

_COLOR_HEX: dict[str, str] = {
    "cyan": "#38bdf8",
    "orange": "#f97316",
    "emerald": "#22c55e",
    "violet": "#a78bfa",
    "rose": "#fb7185",
}

_MAP_COLOR_HEX: dict[str, str] = {
    "cyan": "#0284c7",
    "orange": "#ea580c",
    "emerald": "#059669",
    "violet": "#7c3aed",
    "rose": "#e11d48",
}

_MATH_FUNCS = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "exp": math.exp,
    "ln": math.log,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "sqrt": math.sqrt,
    "cbrt": lambda v: math.copysign(abs(v) ** (1.0 / 3.0), v),
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
}


def _tokenize_math(expr: str) -> list[tuple[str, Any]]:
    s = (expr or "").replace("**", "^").replace("−", "-").strip()
    tokens: list[tuple[str, Any]] = []
    i = 0
    n = len(s)
    while i < n:
        ch = s[i]
        if ch.isspace():
            i += 1
            continue
        if ch.isdigit() or ch == ".":
            j = i
            while j < n and (s[j].isdigit() or s[j] in ".eE"):
                if s[j] in "eE" and j + 1 < n and s[j + 1] in "+-":
                    j += 2
                else:
                    j += 1
            try:
                val = float(s[i:j])
            except ValueError:
                return []
            tokens.append(("num", val))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (s[j].isalnum() or s[j] == "_"):
                j += 1
            tokens.append(("id", s[i:j].lower()))
            i = j
            continue
        if ch in "+-*/^":
            tokens.append(("op", ch))
            i += 1
            continue
        if ch == "(":
            tokens.append(("lparen", "("))
            i += 1
            continue
        if ch == ")":
            tokens.append(("rparen", ")"))
            i += 1
            continue
        i += 1

    with_mult: list[tuple[str, Any]] = []
    for k, cur in enumerate(tokens):
        if k > 0:
            prev = tokens[k - 1]
            prev_is_val = (
                prev[0] == "num"
                or prev[0] == "rparen"
                or (prev[0] == "id" and prev[1] not in _MATH_FUNCS)
            )
            cur_starts_val = cur[0] in ("num", "lparen", "id")
            if prev_is_val and cur_starts_val:
                with_mult.append(("op", "*"))
        with_mult.append(cur)
    return with_mult


def evaluate_math_expr(expr: str | None, x_val: float, y_val: float = 0.0) -> float | None:
    """Safely evaluate a scalar mathematical expression at (x, y) without `eval`."""
    if not expr:
        return None
    tokens = _tokenize_math(expr)
    if not tokens:
        return None
    pos = 0

    def parse_expr() -> float:
        nonlocal pos
        left = parse_term()
        while pos < len(tokens) and tokens[pos][0] == "op" and tokens[pos][1] in ("+", "-"):
            op = tokens[pos][1]
            pos += 1
            right = parse_term()
            left = left + right if op == "+" else left - right
        return left

    def parse_term() -> float:
        nonlocal pos
        left = parse_power()
        while pos < len(tokens) and tokens[pos][0] == "op" and tokens[pos][1] in ("*", "/"):
            op = tokens[pos][1]
            pos += 1
            right = parse_power()
            left = left * right if op == "*" else left / right
        return left

    def parse_power() -> float:
        nonlocal pos
        base = parse_unary()
        if pos < len(tokens) and tokens[pos] == ("op", "^"):
            pos += 1
            exp = parse_power()
            return base ** exp
        return base

    def parse_unary() -> float:
        nonlocal pos
        if pos < len(tokens) and tokens[pos][0] == "op" and tokens[pos][1] in ("+", "-"):
            op = tokens[pos][1]
            pos += 1
            val = parse_unary()
            return -val if op == "-" else val
        return parse_primary()

    def parse_primary() -> float:
        nonlocal pos
        if pos >= len(tokens):
            return float("nan")
        kind, val = tokens[pos]
        if kind == "num":
            pos += 1
            return float(val)
        if kind == "id":
            pos += 1
            if val == "x":
                return x_val
            if val == "y":
                return y_val
            if val == "pi":
                return math.pi
            if val == "e":
                return math.e
            if val == "tau":
                return math.tau
            fn = _MATH_FUNCS.get(val)
            if fn is not None:
                return fn(parse_primary())
            return float("nan")
        if kind == "lparen":
            pos += 1
            inner = parse_expr()
            if pos < len(tokens) and tokens[pos][0] == "rparen":
                pos += 1
            return inner
        return float("nan")

    try:
        res = parse_expr()
        if isinstance(res, complex) or not math.isfinite(res):
            return None
        return float(res)
    except Exception:
        return None


def _nice_step(span: float, ticks: int = 6) -> float:
    raw = abs(span) / max(1, ticks)
    if raw <= 0:
        return 1.0
    p = 10.0 ** math.floor(math.log10(raw))
    norm = raw / p
    if norm < 1.5:
        return p
    if norm < 3.5:
        return 2 * p
    if norm < 7.5:
        return 5 * p
    return 10 * p


def _fmt_tick(n: float) -> str:
    if abs(n) < 1e-9:
        return "0"
    if abs(n) >= 1000 or (0 < abs(n) < 0.01):
        return f"{n:.1e}"
    return f"{round(n, 2):g}"


def render_visual_graph_svg(graph: VisualGraphSpec) -> Markup:
    """Render crisp printable vector SVG graph matching CalcMethods plot clarity."""
    W, H = 640, 270
    pad_l, pad_r, pad_t, pad_b = 50, 20, 24, 34
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    x_min = graph.x_min
    x_max = graph.x_max if graph.x_max > graph.x_min else graph.x_min + 4.0
    y_min = graph.y_min
    y_max = graph.y_max if graph.y_max > graph.y_min else graph.y_min + 4.0

    def px(x: float) -> float:
        return pad_l + ((x - x_min) / (x_max - x_min)) * plot_w

    def py(y: float) -> float:
        return pad_t + ((y_max - y) / (y_max - y_min)) * plot_h

    parts: list[str] = [
        f'<div class="diagram-figure chart-box" style="background:#ffffff;border:1px solid #cbd5e1;border-radius:8px;padding:10px;margin:10px 0;break-inside:avoid;">',
        f'<div style="font-weight:700;font-size:10pt;color:#0f172a;margin-bottom:4px;">{html.escape(graph.title)}'
        + (f' <span style="font-weight:400;color:#64748b;font-size:8.5pt;">— {html.escape(graph.subtitle)}</span>' if graph.subtitle else "")
        + "</div>",
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" style="width:100%;height:auto;border-radius:6px;background:#0b1220;">',
        f'<defs><clipPath id="clip-{html.escape(graph.graph_id)}"><rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}"/></clipPath></defs>',
    ]

    # Grid & Ticks
    x_step = _nice_step(x_max - x_min, 6)
    y_step = _nice_step(y_max - y_min, 5)
    xv = math.ceil(x_min / x_step) * x_step
    while xv <= x_max + 1e-9:
        gx = px(xv)
        parts.append(f'<line x1="{gx:.1f}" y1="{pad_t}" x2="{gx:.1f}" y2="{pad_t + plot_h}" stroke="#1e293b" stroke-width="1"/>')
        parts.append(f'<text x="{gx:.1f}" y="{H - 12}" text-anchor="middle" fill="#94a3b8" font-size="9" font-family="monospace">{_fmt_tick(xv)}</text>')
        xv += x_step

    yv = math.ceil(y_min / y_step) * y_step
    while yv <= y_max + 1e-9:
        gy = py(yv)
        parts.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{pad_l + plot_w}" y2="{gy:.1f}" stroke="#1e293b" stroke-width="1"/>')
        parts.append(f'<text x="{pad_l - 6}" y="{gy + 3:.1f}" text-anchor="end" fill="#94a3b8" font-size="9" font-family="monospace">{_fmt_tick(yv)}</text>')
        yv += y_step

    # Axes & clipped graphics
    parts.append(f'<g clip-path="url(#clip-{html.escape(graph.graph_id)})">')
    if x_min <= 0 <= x_max:
        parts.append(f'<line x1="{px(0):.1f}" y1="{pad_t}" x2="{px(0):.1f}" y2="{pad_t + plot_h}" stroke="#475569" stroke-width="1.2"/>')
    if y_min <= 0 <= y_max:
        parts.append(f'<line x1="{pad_l}" y1="{py(0):.1f}" x2="{pad_l + plot_w}" y2="{py(0):.1f}" stroke="#475569" stroke-width="1.2"/>')

    # ODE Slope Field
    if graph.slope_field_dy_dx:
        cols, rows = 12, 8
        for i in range(cols + 1):
            fx = x_min + (i / cols) * (x_max - x_min)
            for j in range(rows + 1):
                fy = y_min + (j / rows) * (y_max - y_min)
                sl = evaluate_math_expr(graph.slope_field_dy_dx, fx, fy)
                if sl is None:
                    continue
                ang = math.atan2(-sl * (plot_h / (y_max - y_min)), plot_w / (x_max - x_min))
                cx, cy = px(fx), py(fy)
                dx, dy = math.cos(ang) * 6.5, math.sin(ang) * 6.5
                parts.append(f'<line x1="{cx - dx:.1f}" y1="{cy - dy:.1f}" x2="{cx + dx:.1f}" y2="{cy + dy:.1f}" stroke="#64748b" stroke-opacity="0.45" stroke-width="1"/>')

    # Shaded Region
    if graph.shaded_region and graph.curves:
        sh = graph.shaded_region
        c_idx = min(max(0, sh.curve_index), len(graph.curves) - 1)
        expr = graph.curves[c_idx].expression
        if expr:
            n_sl = max(1, sh.slices)
            h_step = (sh.b - sh.a) / n_sl
            y0_px = py(0)
            for i in range(n_sl):
                xa = sh.a + i * h_step
                xb = xa + h_step
                ya = evaluate_math_expr(expr, xa)
                yb = evaluate_math_expr(expr, xb)
                if ya is None or yb is None:
                    continue
                poly_pts = f"{px(xa):.1f},{y0_px:.1f} {px(xa):.1f},{py(ya):.1f} {px(xb):.1f},{py(yb):.1f} {px(xb):.1f},{y0_px:.1f}"
                parts.append(f'<polygon points="{poly_pts}" fill="#22c55e" fill-opacity="0.22" stroke="#f97316" stroke-opacity="0.7" stroke-width="1"/>')

    # Curves & Points
    for c in graph.curves:
        stroke = _COLOR_HEX.get(c.color, "#38bdf8")
        dash = ' stroke-dasharray="6,4"' if c.dashed else ""
        if c.expression and graph.graph_kind == "function_plot":
            seg: list[str] = []
            for s in range(160):
                xv = x_min + (s / 159.0) * (x_max - x_min)
                yv = evaluate_math_expr(c.expression, xv)
                if yv is None or abs(yv) > (y_max - y_min) * 8 + 100:
                    if len(seg) > 1:
                        parts.append(f'<polyline fill="none" stroke="{stroke}" stroke-width="2.2"{dash} points="{" ".join(seg)}"/>')
                    seg = []
                    continue
                seg.append(f"{px(xv):.1f},{py(yv):.1f}")
            if len(seg) > 1:
                parts.append(f'<polyline fill="none" stroke="{stroke}" stroke-width="2.2"{dash} points="{" ".join(seg)}"/>')
        elif c.points:
            if graph.plot_style == "bar":
                py0 = py(max(y_min, min(y_max, 0)))
                bw = max(8.0, min(26.0, (plot_w / max(1, len(c.points))) * 0.45))
                for pt in c.points:
                    bx = px(pt.x) - bw / 2
                    by = py(pt.y)
                    parts.append(f'<rect x="{bx:.1f}" y="{min(by, py0):.1f}" width="{bw:.1f}" height="{abs(py0 - by):.1f}" fill="{stroke}" fill-opacity="0.82"/>')
            else:
                if graph.plot_style == "line" and len(c.points) > 1:
                    pts_s = " ".join(f"{px(p.x):.1f},{py(p.y):.1f}" for p in c.points)
                    parts.append(f'<polyline fill="none" stroke="{stroke}" stroke-width="2.2"{dash} points="{pts_s}"/>')
                for pt in c.points:
                    parts.append(f'<circle cx="{px(pt.x):.1f}" cy="{py(pt.y):.1f}" r="3.2" fill="{stroke}"/>')

    # Interactive Tangent Preview at x0
    if graph.interactive_tangent_x is not None and graph.curves and graph.curves[0].expression:
        tx = graph.interactive_tangent_x
        expr0 = graph.curves[0].expression
        fx0 = evaluate_math_expr(expr0, tx)
        fp = evaluate_math_expr(expr0, tx + 1e-4)
        fm = evaluate_math_expr(expr0, tx - 1e-4)
        if fx0 is not None and fp is not None and fm is not None:
            slope = (fp - fm) / 2e-4
            y1 = fx0 + slope * (x_min - tx)
            y2 = fx0 + slope * (x_max - tx)
            parts.append(f'<line x1="{px(x_min):.1f}" y1="{py(y1):.1f}" x2="{px(x_max):.1f}" y2="{py(y2):.1f}" stroke="#f97316" stroke-width="1.6" stroke-dasharray="6,4"/>')
            parts.append(f'<circle cx="{px(tx):.1f}" cy="{py(fx0):.1f}" r="4" fill="#f97316" stroke="#ffffff" stroke-width="1.2"/>')

    # Highlight Points with collision-free smart label placement
    placed_boxes: list[tuple[float, float, float, float]] = []
    for hp in graph.highlight_points:
        col = _COLOR_HEX.get(hp.color, "#22c55e")
        hx, hy = px(hp.x), py(hp.y)
        parts.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="4.5" fill="{col}" stroke="#0b1220" stroke-width="1.2"/>')
        lbl_w = max(24.0, len(hp.label) * 5.7 + 6.0)
        lbl_h = 13.0
        candidates = [
            (7.0, -7.0, "start"),
            (7.0, 14.0, "start"),
            (-7.0, -7.0, "end"),
            (-7.0, 14.0, "end"),
            (7.0, -21.0, "start"),
            (7.0, 26.0, "start"),
            (-7.0, -21.0, "end"),
            (-7.0, 26.0, "end"),
        ]
        chosen: tuple[float, float, str] = (7.0, -7.0, "start")
        chosen_box: tuple[float, float, float, float] | None = None
        for dx, dy, anchor in candidates:
            tx = hx + dx
            ty = hy + dy
            bx0 = tx if anchor == "start" else tx - lbl_w
            bx1 = bx0 + lbl_w
            by0 = ty - lbl_h + 2.0
            by1 = ty + 2.0
            if bx0 < pad_l + 2 or bx1 > pad_l + plot_w - 2 or by0 < pad_t + 2 or by1 > pad_t + plot_h - 2:
                continue
            overlaps = any(not (bx1 < ox0 or bx0 > ox1 or by1 < oy0 or by0 > oy1) for ox0, oy0, ox1, oy1 in placed_boxes)
            if not overlaps:
                chosen = (tx, ty, anchor)
                chosen_box = (bx0, by0, bx1, by1)
                break
        if chosen_box is None:
            tx = min(max(hx + 7.0, pad_l + 4), pad_l + plot_w - lbl_w - 2)
            ty = min(max(hy - 7.0 + len(placed_boxes) * 14.0, pad_t + 12), pad_t + plot_h - 4)
            chosen = (tx, ty, "start")
            chosen_box = (tx, ty - lbl_h + 2.0, tx + lbl_w, ty + 2.0)
        placed_boxes.append(chosen_box)
        tx, ty, anchor = chosen
        parts.append(
            f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="{anchor}" '
            f'fill="#f8fafc" stroke="#0b1220" stroke-width="2.5" paint-order="stroke" '
            f'font-size="9.5" font-weight="700" font-family="sans-serif">{html.escape(hp.label)}</text>'
        )

    parts.append("</g>")
    parts.append(f'<rect x="{pad_l}" y="{pad_t}" width="{plot_w}" height="{plot_h}" fill="none" stroke="#334155" stroke-width="1"/>')
    parts.append("</svg>")

    # Curve Legend & Takeaway (include every plotted series & overlay!)
    legend_items: list[str] = []
    for c in graph.curves:
        chex = _COLOR_HEX.get(c.color, "#38bdf8")
        if c.dashed:
            swatch = f'<span style="display:inline-block;width:14px;height:0;border-top:2.5px dashed {chex};"></span>'
        else:
            swatch = f'<span style="display:inline-block;width:12px;height:3px;border-radius:2px;background:{chex};"></span>'
        legend_items.append(
            f'<span style="display:inline-flex;align-items:center;gap:5px;margin-right:11px;font-size:8.5pt;color:#334155;">'
            f'{swatch}{html.escape(c.label)}</span>'
        )
    if graph.interactive_tangent_x is not None:
        legend_items.append(
            '<span style="display:inline-flex;align-items:center;gap:5px;margin-right:11px;font-size:8.5pt;color:#334155;">'
            '<span style="display:inline-block;width:14px;height:0;border-top:2.5px dashed #f97316;"></span>Tangent Line</span>'
        )
    if graph.shaded_region is not None:
        legend_items.append(
            '<span style="display:inline-flex;align-items:center;gap:5px;margin-right:11px;font-size:8.5pt;color:#334155;">'
            '<span style="display:inline-block;width:10px;height:10px;border-radius:2px;background:rgba(34,197,94,0.35);border:1px solid #f97316;"></span>Approx Integral Region</span>'
        )
    parts.append(f'<div style="margin-top:4px;display:flex;flex-wrap:wrap;align-items:center;">{" ".join(legend_items)}</div>')
    if graph.key_takeaway:
        parts.append(f'<div style="margin-top:4px;font-size:8.5pt;color:#065f46;background:#ecfdf5;padding:4px 8px;border-radius:4px;"><strong>Takeaway:</strong> {html.escape(graph.key_takeaway)}</div>')
    parts.append("</div>")
    return Markup("".join(parts))


@lru_cache(maxsize=1)
def _load_geo_outlines() -> dict[str, Any]:
    if not _GEO_PATH.exists():
        return {"world": [], "india": [], "india_neighbors": []}
    return json.loads(_GEO_PATH.read_text(encoding="utf-8"))


def render_interactive_map_svg(map_spec: InteractiveMapSpec) -> Markup:
    """Render clean, labeled geographic/historical India or World map SVG for PDFs."""
    outlines = _load_geo_outlines()
    W, H = 640, 310
    is_india = map_spec.region == "india"
    min_lon, max_lon = (66.5, 98.5) if is_india else (-170.0, 180.0)
    min_lat, max_lat = (5.5, 37.8) if is_india else (-58.0, 78.0)
    cos_lat = math.cos(math.radians(22.0)) if is_india else 1.0

    lon_span = (max_lon - min_lon) * cos_lat
    lat_span = max_lat - min_lat
    scale = min((W - 24) / lon_span, (H - 24) / lat_span)
    cx_lon = (min_lon + max_lon) / 2.0
    cy_lat = (min_lat + max_lat) / 2.0

    def px(lon: float) -> float:
        return W / 2.0 + (lon - cx_lon) * cos_lat * scale

    def py(lat: float) -> float:
        return H / 2.0 - (lat - cy_lat) * scale

    parts: list[str] = [
        f'<div class="diagram-figure" style="background:#ffffff;border:1px solid #bae6fd;border-radius:8px;padding:10px;margin:10px 0;break-inside:avoid;">',
        f'<div style="font-weight:700;font-size:10pt;color:#0f172a;margin-bottom:4px;">{html.escape(map_spec.title)} '
        f'<span style="font-size:8pt;background:#d1fae5;color:#065f46;padding:1px 6px;border-radius:99px;">{"India" if is_india else "World"} Map</span></div>',
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" style="width:100%;height:auto;background:#e0f2fe;border-radius:6px;border:1px solid #bae6fd;">',
    ]

    def add_rings(rings: list[list[list[float]]], fill: str, stroke: str, sw: float) -> None:
        for ring in rings:
            if len(ring) < 3:
                continue
            pts = " ".join(f"{px(p[0]):.1f},{py(p[1]):.1f}" for p in ring)
            parts.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    if is_india:
        add_rings(outlines.get("india_neighbors", []), "#f1f5f9", "#cbd5e1", 0.8)
        add_rings(outlines.get("india", []), "#fefce8", "#78350f", 1.3)
    else:
        add_rings(outlines.get("world", []), "#fefce8", "#94a3b8", 0.9)

    for z in map_spec.zones:
        col = _MAP_COLOR_HEX.get(z.color, "#059669")
        pts = " ".join(f"{px(p.lon):.1f},{py(p.lat):.1f}" for p in z.points)
        parts.append(f'<polygon points="{pts}" fill="{col}" fill-opacity="0.22" stroke="{col}" stroke-width="1.3" stroke-dasharray="4,3"/>')

    for r in map_spec.routes:
        col = _MAP_COLOR_HEX.get(r.color, "#ea580c")
        pts = " ".join(f"{px(p.lon):.1f},{py(p.lat):.1f}" for p in r.points)
        parts.append(f'<polyline fill="none" stroke="{col}" stroke-width="2.0" stroke-dasharray="6,3" points="{pts}"/>')

    for idx, m in enumerate(map_spec.markers, start=1):
        mx, my = px(m.lon), py(m.lat)
        parts.append(f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="6.5" fill="#ea580c" stroke="#ffffff" stroke-width="1.5"/>')
        parts.append(f'<text x="{mx:.1f}" y="{my + 3:.1f}" text-anchor="middle" fill="#ffffff" font-size="8" font-weight="700" font-family="sans-serif">{idx}</text>')
        parts.append(f'<text x="{mx + 9:.1f}" y="{my + 3:.1f}" fill="#0f172a" font-size="8.5" font-weight="700" font-family="sans-serif">{html.escape(m.label)}</text>')

    parts.append("</svg>")

    # Legend grid of markers
    parts.append('<ul style="margin:6px 0 0 0;padding-left:16px;font-size:8.5pt;color:#1e293b;">')
    for idx, m in enumerate(map_spec.markers, start=1):
        sig = f" — <em>{html.escape(m.exam_significance)}</em>" if m.exam_significance else ""
        parts.append(f'<li><strong>#{idx} {html.escape(m.label)}</strong> ({html.escape(m.category)}): {html.escape(m.description)}{sig}</li>')
    parts.append("</ul>")
    if map_spec.study_tip:
        parts.append(f'<div style="margin-top:4px;font-size:8.5pt;color:#92400e;background:#fef3c7;padding:4px 8px;border-radius:4px;"><strong>Map Tip:</strong> {html.escape(map_spec.study_tip)}</div>')
    parts.append("</div>")
    return Markup("".join(parts))

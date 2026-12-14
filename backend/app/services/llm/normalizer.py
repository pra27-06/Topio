"""Pre-validation LLM JSON normalizers for strict Pydantic v2 schemas.

Heals common LLM JSON formatting quirks (None instead of [], numeric/bool values
where strings are expected, slightly over-long titles/lists, DiagramReference
empty/dual fields) BEFORE Pydantic `extra='forbid'` validation runs, without
altering valid content.
"""

from __future__ import annotations

import json
import re
from typing import Any, Type, TypeVar

from pydantic import BaseModel

TModel = TypeVar("TModel", bound=BaseModel)

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


_TRAILING_COMMA_RE = re.compile(r",(\s*[}\]])")


def _repair_truncated_json(text: str) -> str:
    """Close unterminated strings, trim dangling tokens, and close open brackets/braces."""
    s = text.strip()
    start = s.find("{")
    if start > 0:
        s = s[start:]
    if not s:
        return s

    stack: list[str] = []
    in_string = False
    escape = False
    for ch in s:
        if escape:
            escape = False
            continue
        if in_string:
            if ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch in ("{", "["):
            stack.append("}" if ch == "{" else "]")
        elif ch in ("}", "]"):
            if stack and stack[-1] == ch:
                stack.pop()

    # If ended mid-escape or mid-string, cleanly close the string
    if escape:
        s = s[:-1]
    if in_string:
        s += '"'

    # Trim trailing dangling separators or partial colons before closing containers
    s = s.rstrip()
    if s.endswith(":"):
        s += " null"
    elif s.endswith(","):
        s = s[:-1]

    while stack:
        closing = stack.pop()
        s = s.rstrip()
        if s.endswith(","):
            s = s[:-1]
        elif s.endswith(":"):
            s += " null"
        s += closing

    s = _TRAILING_COMMA_RE.sub(r"\1", s)
    return s


def parse_llm_json(raw_text: str) -> dict[str, Any]:
    """Parse raw LLM JSON text, stripping fences and repairing truncated outputs if needed."""
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = _CODE_FENCE_RE.sub("", cleaned).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        repaired = _repair_truncated_json(cleaned)
        data = json.loads(repaired)
    if not isinstance(data, dict):
        raise ValueError(f"Expected top-level JSON object, got {type(data).__name__}.")
    return data


def _to_str(val: Any, *, max_len: int | None = None, default: str = "") -> str:
    if val is None:
        s = default
    elif isinstance(val, (str, int, float, bool)):
        s = str(val).strip()
    else:
        s = json.dumps(val, ensure_ascii=False)
    if max_len is not None and len(s) > max_len:
        s = s[:max_len].rstrip()
    return s


def _to_opt_str(val: Any, *, max_len: int | None = None) -> str | None:
    if val is None:
        return None
    s = _to_str(val, max_len=max_len)
    return s if s else None


def _to_list(val: Any) -> list[Any]:
    if val is None:
        return []
    if isinstance(val, list):
        return val
    return [val]


def _to_str_list(val: Any, *, max_items: int | None = None, max_len: int | None = None) -> list[str]:
    items = [_to_str(x, max_len=max_len) for x in _to_list(val)]
    items = [x for x in items if x]
    if max_items is not None:
        items = items[:max_items]
    return items


def _to_int(val: Any, *, default: int = 1, min_val: int | None = None, max_val: int | None = None) -> int:
    try:
        num = int(round(float(val)))
    except Exception:
        num = default
    if min_val is not None:
        num = max(min_val, num)
    if max_val is not None:
        num = min(max_val, num)
    return num


def _normalize_diagram_ref(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    pdf_id = _to_opt_str(raw.get("pdf_diagram_id"))
    web_q = _to_opt_str(raw.get("web_search_query"))
    caption = _to_str(raw.get("caption"), max_len=240, default="Textbook reference diagram")

    # Enforce mutual exclusion required by DiagramReference
    if pdf_id and web_q:
        web_q = None
    elif not pdf_id and not web_q:
        if not caption:
            return None
        web_q = caption

    return {
        "pdf_diagram_id": pdf_id,
        "web_search_query": web_q,
        "caption": caption,
    }


def _normalize_table_block(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    headers = _to_str_list(raw.get("headers"))
    if len(headers) < 2:
        return None
    rows_raw = _to_list(raw.get("rows"))
    rows = [[_to_str(cell) for cell in _to_list(r)] for r in rows_raw]
    rows = [r for r in rows if r]
    if not rows:
        return None
    return {
        "caption": _to_str(raw.get("caption"), max_len=140, default="Comparison Table"),
        "headers": headers,
        "rows": rows,
    }


def _normalize_flowchart_block(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    nodes_raw = _to_list(raw.get("nodes"))[:8]
    nodes: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    for idx, n in enumerate(nodes_raw, start=1):
        if not isinstance(n, dict):
            continue
        nid = _to_str(n.get("id") or f"n{idx}", max_len=24, default=f"n{idx}")
        label = _to_str(n.get("label"), max_len=55)
        if not label or nid in seen_ids:
            continue
        seen_ids.add(nid)
        nodes.append({"id": nid, "label": label})
    if len(nodes) < 2:
        return None

    edges: list[dict[str, Any]] = []
    for e in _to_list(raw.get("edges")):
        if not isinstance(e, dict):
            continue
        f_id = _to_str(e.get("from_id"), max_len=24)
        t_id = _to_str(e.get("to_id"), max_len=24)
        if f_id in seen_ids and t_id in seen_ids:
            edges.append(
                {
                    "from_id": f_id,
                    "to_id": t_id,
                    "label": _to_opt_str(e.get("label"), max_len=30),
                }
            )
    if not edges:
        edges = [{"from_id": nodes[0]["id"], "to_id": nodes[1]["id"], "label": None}]

    direction = str(raw.get("direction", "TD")).upper()
    if direction not in ("LR", "TD"):
        direction = "TD"

    return {
        "title": _to_str(raw.get("title"), max_len=120, default="Concept Flow"),
        "direction": direction,
        "nodes": nodes,
        "edges": edges,
    }


_ALLOWED_PLOT_COLORS = {"cyan", "orange", "emerald", "violet", "rose"}


def _normalize_plot_color(val: Any, default: str = "cyan") -> str:
    low = _to_str(val, default=default).lower()
    if low in _ALLOWED_PLOT_COLORS:
        return low
    alias = {
        "blue": "cyan",
        "sky": "cyan",
        "green": "emerald",
        "teal": "emerald",
        "red": "rose",
        "pink": "rose",
        "purple": "violet",
        "indigo": "violet",
        "amber": "orange",
        "yellow": "orange",
        "gold": "orange",
    }
    return alias.get(low, default)


def _to_float(val: Any, *, default: float = 0.0, min_val: float | None = None, max_val: float | None = None) -> float:
    try:
        num = float(val)
        if num != num:  # NaN
            num = default
    except Exception:
        num = default
    if min_val is not None:
        num = max(min_val, num)
    if max_val is not None:
        num = min(max_val, num)
    return num


def _normalize_visual_graph(raw: Any, fallback_idx: int = 1) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    curves_out: list[dict[str, Any]] = []
    default_colors = ["cyan", "orange", "emerald", "violet", "rose"]
    for c_idx, raw_c in enumerate(_to_list(raw.get("curves"))):
        if not isinstance(raw_c, dict):
            continue
        expr = _to_opt_str(raw_c.get("expression"))
        pts_out: list[dict[str, float]] = []
        for p in _to_list(raw_c.get("points")):
            if isinstance(p, dict) and p.get("x") is not None and p.get("y") is not None:
                pts_out.append({"x": _to_float(p.get("x")), "y": _to_float(p.get("y"))})
            elif isinstance(p, (list, tuple)) and len(p) >= 2:
                pts_out.append({"x": _to_float(p[0]), "y": _to_float(p[1])})
        if not expr and not pts_out:
            continue
        curves_out.append(
            {
                "label": _to_str(raw_c.get("label"), max_len=80, default=f"Curve {c_idx + 1}"),
                "expression": expr,
                "points": pts_out,
                "color": _normalize_plot_color(raw_c.get("color"), default_colors[c_idx % len(default_colors)]),
                "dashed": bool(raw_c.get("dashed", False)),
            }
        )
    if not curves_out:
        return None

    x_min = _to_float(raw.get("x_min"), default=-5.0)
    x_max = _to_float(raw.get("x_max"), default=5.0)
    if x_max <= x_min:
        x_max = x_min + 4.0
    y_min = _to_float(raw.get("y_min"), default=-5.0)
    y_max = _to_float(raw.get("y_max"), default=5.0)
    if y_max <= y_min:
        y_max = y_min + 4.0

    pts_hi: list[dict[str, Any]] = []
    for hp in _to_list(raw.get("highlight_points")):
        if not isinstance(hp, dict) or hp.get("x") is None or hp.get("y") is None:
            continue
        pts_hi.append(
            {
                "x": _to_float(hp.get("x")),
                "y": _to_float(hp.get("y")),
                "label": _to_str(hp.get("label"), max_len=60, default="Point"),
                "color": _normalize_plot_color(hp.get("color"), "emerald"),
            }
        )

    shaded_out = None
    raw_sh = raw.get("shaded_region")
    if isinstance(raw_sh, dict) and raw_sh.get("a") is not None and raw_sh.get("b") is not None:
        sh_mode = _to_str(raw_sh.get("mode"), default="trapezoids").lower()
        if sh_mode not in ("smooth", "trapezoids", "simpson"):
            sh_mode = "trapezoids"
        shaded_out = {
            "curve_index": _to_int(raw_sh.get("curve_index"), default=0, min_val=0, max_val=len(curves_out) - 1),
            "a": _to_float(raw_sh.get("a")),
            "b": _to_float(raw_sh.get("b")),
            "slices": _to_int(raw_sh.get("slices"), default=4, min_val=1, max_val=24),
            "mode": sh_mode,
        }

    gkind = _to_str(raw.get("graph_kind"), default="function_plot").lower()
    if gkind not in ("function_plot", "data_plot"):
        gkind = "function_plot" if any(c["expression"] for c in curves_out) else "data_plot"
    pstyle = _to_str(raw.get("plot_style"), default="line").lower()
    if pstyle not in ("line", "scatter", "bar"):
        pstyle = "line"
    tangent_x = None
    if raw.get("interactive_tangent_x") is not None:
        tangent_x = _to_float(raw.get("interactive_tangent_x"))

    return {
        "graph_id": _to_str(raw.get("graph_id"), max_len=32, default=f"GR-{fallback_idx:02d}"),
        "title": _to_str(raw.get("title"), max_len=120, default="Visual Graph"),
        "subtitle": _to_str(raw.get("subtitle"), max_len=200, default=""),
        "graph_kind": gkind,
        "x_label": _to_str(raw.get("x_label"), max_len=40, default="x"),
        "y_label": _to_str(raw.get("y_label"), max_len=40, default="y"),
        "x_min": x_min,
        "x_max": x_max,
        "y_min": y_min,
        "y_max": y_max,
        "curves": curves_out,
        "highlight_points": pts_hi,
        "shaded_region": shaded_out,
        "interactive_tangent_x": tangent_x,
        "slope_field_dy_dx": _to_opt_str(raw.get("slope_field_dy_dx")),
        "plot_style": pstyle,
        "key_takeaway": _to_str(raw.get("key_takeaway"), max_len=260, default=""),
    }


def _normalize_lat_lon_list(raw_pts: Any) -> list[dict[str, float]]:
    out: list[dict[str, float]] = []
    for p in _to_list(raw_pts):
        if isinstance(p, dict) and p.get("lat") is not None and p.get("lon") is not None:
            out.append(
                {
                    "lat": _to_float(p.get("lat"), min_val=-85.0, max_val=85.0),
                    "lon": _to_float(p.get("lon"), min_val=-180.0, max_val=180.0),
                }
            )
        elif isinstance(p, (list, tuple)) and len(p) >= 2:
            out.append(
                {
                    "lat": _to_float(p[0], min_val=-85.0, max_val=85.0),
                    "lon": _to_float(p[1], min_val=-180.0, max_val=180.0),
                }
            )
    return out


def _normalize_interactive_map(raw: Any, fallback_idx: int = 1) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    markers_out: list[dict[str, Any]] = []
    for m_idx, rm in enumerate(_to_list(raw.get("markers")), start=1):
        if not isinstance(rm, dict) or rm.get("lat") is None or rm.get("lon") is None:
            continue
        desc = _to_str(rm.get("description"), max_len=260, default="Key syllabus location")
        if len(desc) < 2:
            desc = "Key syllabus location"
        markers_out.append(
            {
                "marker_id": _to_str(rm.get("marker_id"), max_len=32, default=f"MK-{m_idx:02d}"),
                "label": _to_str(rm.get("label"), max_len=90, default=f"Location {m_idx}"),
                "category": _to_str(rm.get("category"), max_len=40, default="Location"),
                "lat": _to_float(rm.get("lat"), min_val=-85.0, max_val=85.0),
                "lon": _to_float(rm.get("lon"), min_val=-180.0, max_val=180.0),
                "description": desc,
                "exam_significance": _to_str(rm.get("exam_significance"), max_len=220, default=""),
            }
        )
    if not markers_out:
        return None

    routes_out = []
    for rr in _to_list(raw.get("routes")):
        if not isinstance(rr, dict):
            continue
        pts = _normalize_lat_lon_list(rr.get("points"))
        if len(pts) >= 2:
            routes_out.append(
                {
                    "label": _to_str(rr.get("label"), max_len=90, default="Route"),
                    "points": pts,
                    "color": _normalize_plot_color(rr.get("color"), "orange"),
                }
            )

    zones_out = []
    for rz in _to_list(raw.get("zones")):
        if not isinstance(rz, dict):
            continue
        pts = _normalize_lat_lon_list(rz.get("points"))
        if len(pts) >= 3:
            zones_out.append(
                {
                    "label": _to_str(rz.get("label"), max_len=90, default="Region"),
                    "points": pts,
                    "color": _normalize_plot_color(rz.get("color"), "emerald"),
                }
            )

    region = _to_str(raw.get("region"), default="india").lower()
    if region not in ("india", "world"):
        region = "india"
    default_lat = 22.5 if region == "india" else 20.0
    default_lon = 79.0 if region == "india" else 10.0

    return {
        "map_id": _to_str(raw.get("map_id"), max_len=32, default=f"MAP-{fallback_idx:02d}"),
        "title": _to_str(raw.get("title"), max_len=120, default="Interactive Study Map"),
        "region": region,
        "center_lat": _to_float(raw.get("center_lat"), default=default_lat, min_val=-85.0, max_val=85.0),
        "center_lon": _to_float(raw.get("center_lon"), default=default_lon, min_val=-180.0, max_val=180.0),
        "initial_zoom": _to_float(raw.get("initial_zoom"), default=1.0, min_val=0.5, max_val=8.0),
        "markers": markers_out,
        "routes": routes_out,
        "zones": zones_out,
        "study_tip": _to_str(raw.get("study_tip"), max_len=240, default=""),
    }


def _normalize_quick_recall(raw: Any) -> dict[str, str] | None:
    if not isinstance(raw, dict):
        return None
    pic = _to_str(raw.get("visual_mental_picture"), max_len=260)
    when = _to_str(raw.get("when_to_use"), max_len=260)
    mistake = _to_str(raw.get("mistake_to_avoid"), max_len=260)
    if len(pic) >= 3 and len(when) >= 3 and len(mistake) >= 3:
        return {
            "visual_mental_picture": pic,
            "when_to_use": when,
            "mistake_to_avoid": mistake,
        }
    return None


def _normalize_language(val: Any, *, default: str = "Formal English") -> str:
    s = _to_str(val).lower()
    if "hinglish" in s:
        return "Hinglish"
    if "english" in s:
        return "Formal English"
    return default


def normalize_school_notes_dict(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    out["doc_type"] = "school_notes"
    out["class_level"] = _to_int(out.get("class_level"), default=10, min_val=6, max_val=12)
    out["subject"] = _to_str(out.get("subject"), max_len=80, default="Science")
    out["language"] = _normalize_language(out.get("language"))
    out["chapter_title"] = _to_str(out.get("chapter_title"), max_len=160, default="Chapter Notes")

    objectives = _to_str_list(out.get("learning_objectives"), max_items=6)
    while len(objectives) < 2:
        objectives.append(f"Master core exam concepts of {out['chapter_title']}")
    out["learning_objectives"] = objectives

    topics_out: list[dict[str, Any]] = []
    for t_idx, raw_topic in enumerate(_to_list(out.get("topics")), start=1):
        if not isinstance(raw_topic, dict):
            continue
        subtopics_out: list[dict[str, Any]] = []
        for s_idx, raw_sub in enumerate(_to_list(raw_topic.get("subtopics")), start=1):
            if not isinstance(raw_sub, dict):
                continue
            sub_title = _to_str(raw_sub.get("subtopic_title"), max_len=140, default=f"Subtopic {s_idx}")
            hint_title = _to_str(raw_sub.get("slide_hint_title"), max_len=70, default=sub_title[:70])
            if len(hint_title) < 3:
                hint_title = (sub_title + " Notes")[:70]

            callouts_out = []
            for c in _to_list(raw_sub.get("callouts")):
                if not isinstance(c, dict):
                    continue
                ctype = _to_str(c.get("callout_type"), default="exam_tip").lower()
                if ctype not in ("exam_tip", "definition", "warning", "real_life"):
                    ctype = "exam_tip"
                body = _to_str(c.get("body"))
                if len(body) >= 5:
                    callouts_out.append(
                        {
                            "callout_type": ctype,
                            "title": _to_str(c.get("title"), max_len=100, default="Key Note"),
                            "body": body,
                        }
                    )

            formulas_out = []
            for f in _to_list(raw_sub.get("formulas")):
                if not isinstance(f, dict):
                    continue
                latex = _to_str(f.get("latex"))
                if not latex:
                    continue
                vars_out = []
                for v in _to_list(f.get("variables")):
                    if isinstance(v, dict) and _to_str(v.get("symbol_latex")) and _to_str(v.get("meaning")):
                        vars_out.append(
                            {
                                "symbol_latex": _to_str(v.get("symbol_latex")),
                                "meaning": _to_str(v.get("meaning")),
                            }
                        )
                formulas_out.append(
                    {
                        "label": _to_str(f.get("label"), max_len=120, default="Formula"),
                        "latex": latex,
                        "variables": vars_out,
                    }
                )

            examples_out = []
            for ex in _to_list(raw_sub.get("worked_examples")):
                if not isinstance(ex, dict):
                    continue
                prob = _to_str(ex.get("problem_statement"))
                steps = _to_str_list(ex.get("solution_steps"))
                ans = _to_str(ex.get("final_answer"))
                if len(prob) >= 5 and steps and ans:
                    examples_out.append(
                        {
                            "problem_statement": prob,
                            "given_data": _to_str_list(ex.get("given_data")),
                            "solution_steps": steps,
                            "final_answer": ans,
                        }
                    )

            tables_out = [
                t for t in (_normalize_table_block(tb) for tb in _to_list(raw_sub.get("tables"))) if t
            ]
            diagrams_out = [
                d for d in (_normalize_diagram_ref(dr) for dr in _to_list(raw_sub.get("diagrams"))) if d
            ]
            flowcharts_out = [
                fc
                for fc in (_normalize_flowchart_block(f) for f in _to_list(raw_sub.get("flowcharts")))
                if fc
            ]

            sub_qs_out = []
            for sq in _to_list(raw_sub.get("subtopic_questions")):
                if not isinstance(sq, dict):
                    continue
                q_txt = _to_str(sq.get("question_text"))
                a_txt = _to_str(sq.get("answer_text"))
                if len(q_txt) >= 8 and len(a_txt) >= 5:
                    sub_qs_out.append(
                        {
                            "question_text": q_txt,
                            "marks": _to_int(sq.get("marks"), default=2, min_val=1, max_val=5),
                            "answer_text": a_txt,
                        }
                    )

            core_concepts = _to_str_list(raw_sub.get("core_concepts"))
            if not core_concepts:
                core_concepts = [_to_str(raw_sub.get("beginner_explanation"), default=sub_title)[:180]]

            subtopics_out.append(
                {
                    "subtopic_title": sub_title,
                    "slide_hint_title": hint_title,
                    "beginner_explanation": _to_str(
                        raw_sub.get("beginner_explanation"),
                        default=f"Step-by-step beginner guide to {sub_title}.",
                    ),
                    "core_concepts": core_concepts,
                    "exam_keywords": _to_str_list(raw_sub.get("exam_keywords")),
                    "callouts": callouts_out,
                    "formulas": formulas_out,
                    "worked_examples": examples_out,
                    "tables": tables_out,
                    "diagrams": diagrams_out,
                    "flowcharts": flowcharts_out,
                    "visual_graphs": [
                        vg
                        for idx_g, raw_vg in enumerate(_to_list(raw_sub.get("visual_graphs")), start=1)
                        if (vg := _normalize_visual_graph(raw_vg, idx_g))
                    ],
                    "interactive_maps": [
                        im
                        for idx_m, raw_im in enumerate(_to_list(raw_sub.get("interactive_maps")), start=1)
                        if (im := _normalize_interactive_map(raw_im, idx_m))
                    ],
                    "quick_recall": _normalize_quick_recall(raw_sub.get("quick_recall")),
                    "subtopic_questions": sub_qs_out,
                }
            )

        topic_title = _to_str(raw_topic.get("topic_title"), max_len=140, default=f"Topic {t_idx}")
        topics_out.append(
            {
                "topic_title": topic_title,
                "zero_to_hero_intro": _to_str(
                    raw_topic.get("zero_to_hero_intro"),
                    default=f"Let us understand {topic_title} from absolute basics.",
                ),
                "subtopics": subtopics_out,
            }
        )
    out["topics"] = topics_out

    slides_out: list[dict[str, Any]] = []
    for idx, sl in enumerate(_to_list(out.get("summary_slides"))[:3], start=1):
        if not isinstance(sl, dict):
            continue
        bullets = _to_str_list(sl.get("bullet_points"), max_items=7)
        if len(bullets) >= 2:
            slides_out.append(
                {
                    "slide_title": _to_str(sl.get("slide_title"), max_len=80, default=f"Summary {idx}"),
                    "bullet_points": bullets,
                    "must_remember_formula_latex": _to_opt_str(sl.get("must_remember_formula_latex")),
                }
            )
    out["summary_slides"] = slides_out

    practice_out: list[dict[str, Any]] = []
    for idx, pq in enumerate(_to_list(out.get("mixed_practice_questions")), start=1):
        if not isinstance(pq, dict):
            continue
        q_txt = _to_str(pq.get("question_text"))
        m_ans = _to_str(pq.get("model_answer"))
        m_pts = _to_str_list(pq.get("marking_points"))
        if not m_pts and m_ans:
            m_pts = [m_ans[:120]]
        if len(q_txt) >= 10 and len(m_ans) >= 10 and m_pts:
            practice_out.append(
                {
                    "q_no": _to_int(pq.get("q_no"), default=idx, min_val=1),
                    "marks": _to_int(pq.get("marks"), default=3, min_val=2, max_val=5),
                    "question_text": q_txt,
                    "model_answer": m_ans,
                    "marking_points": m_pts,
                }
            )
    if 1 <= len(practice_out) < 4:
        used_questions = {p["question_text"].lower() for p in practice_out}
        present_marks = {p["marks"] for p in practice_out}
        needed_marks = [m for m in (2, 3, 4, 5) if m not in present_marks] or [3, 4, 5]
        for topic in topics_out:
            for sub in topic.get("subtopics", []):
                for sq in sub.get("subtopic_questions", []):
                    if len(practice_out) >= 4:
                        break
                    q_txt = sq.get("question_text", "").strip()
                    a_txt = sq.get("answer_text", "").strip()
                    if len(q_txt) >= 10 and len(a_txt) >= 10 and q_txt.lower() not in used_questions:
                        m_val = needed_marks.pop(0) if needed_marks else max(2, min(5, int(sq.get("marks", 3))))
                        practice_out.append(
                            {
                                "q_no": len(practice_out) + 1,
                                "marks": m_val,
                                "question_text": q_txt,
                                "model_answer": a_txt,
                                "marking_points": [a_txt[:140]],
                            }
                        )
                        used_questions.add(q_txt.lower())
    out["mixed_practice_questions"] = practice_out
    return out


_LEADING_NUM_RE = re.compile(r"^\s*\d{1,2}[.)]\s+")
_LATEX_TEXT_RE = re.compile(r"\\text\{([^{}]+)\}")
_LATEX_XRIGHTARROW_RE = re.compile(r"\\xrightarrow(?:\[[^\]]*\])?\{([^{}]+)\}")
_LATEX_SUBSCRIPT_MAP = str.maketrans("0123456789+-=()", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎")


def _clean_readable_flow(val: Any, *, max_len: int = 200) -> str | None:
    s = _to_opt_str(val)
    if not s:
        return None
    s = _LATEX_XRIGHTARROW_RE.sub(lambda m: f" →({m.group(1)})→ ", s)
    s = _LATEX_TEXT_RE.sub(r"\1", s)
    s = (
        s.replace("\\leftrightarrow", "↔")
        .replace("\\rightarrow", "→")
        .replace("\\leftarrow", "←")
        .replace("\\to", "→")
        .replace("<->", "↔")
        .replace("->", "→")
        .replace("$", "")
    )
    s = re.sub(r"_\{([0-9+-=()]+)\}", lambda m: m.group(1).translate(_LATEX_SUBSCRIPT_MAP), s)
    s = re.sub(r"_([0-9])", lambda m: m.group(1).translate(_LATEX_SUBSCRIPT_MAP), s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        s = s[:max_len].rstrip()
    return s or None


def normalize_cheat_sheet_dict(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    out["doc_type"] = "cheat_sheet"
    out["aspect_ratio"] = "A4"
    out["language"] = "Simple English"
    out["export_formats"] = ["pdf", "png"]
    out["title"] = _to_str(out.get("title"), max_len=120, default="Quick Revision Cheat Sheet")
    out["subject"] = _to_str(out.get("subject"), max_len=80, default="Science")

    band = _to_str(out.get("class_band"), default="classes_9_12")
    if band not in ("classes_6_8", "classes_9_12", "college"):
        band = "classes_9_12"
    out["class_band"] = band

    topic_revs = []
    for idx, tr in enumerate(_to_list(out.get("topic_revisions"))[:10], start=1):
        if not isinstance(tr, dict):
            continue
        t_name = _LEADING_NUM_RE.sub("", _to_str(tr.get("topic_name"), max_len=120, default=f"Topic {idx}")).strip()
        if len(t_name) < 2:
            t_name = f"Topic {idx}"
        pts = _to_str_list(tr.get("summary_points"), max_items=6)
        if len(pts) == 1:
            pts.append(t_name)
        if len(t_name) >= 2 and len(pts) >= 2:
            topic_revs.append(
                {
                    "topic_name": t_name[:120],
                    "summary_points": pts,
                    "key_equation_or_flow": _clean_readable_flow(tr.get("key_equation_or_flow"), max_len=260),
                }
            )
    out["topic_revisions"] = topic_revs

    syntax_blocks = []
    for sb in _to_list(out.get("code_syntax_blocks"))[:6]:
        if not isinstance(sb, dict):
            continue
        raw_snippet = _heal_code_snippet(_heal_literal_newlines(_to_str(sb.get("syntax_snippet") or sb.get("code"))))
        if len(raw_snippet.strip()) < 5:
            continue
        syntax_blocks.append(
            {
                "title": _to_str(sb.get("title"), max_len=100, default="Algorithm Pattern"),
                "language": _to_str(sb.get("language"), max_len=24, default="C++"),
                "syntax_snippet": raw_snippet[:1500].rstrip(),
                "purpose_note": _to_str(sb.get("purpose_note"), max_len=260, default="Exam-ready syntax pattern"),
            }
        )
    out["code_syntax_blocks"] = syntax_blocks

    cards = []
    for c in _to_list(out.get("formula_cards"))[:12]:
        if isinstance(c, dict) and _to_str(c.get("name")) and _to_str(c.get("latex")):
            cards.append(
                {
                    "name": _to_str(c.get("name"), max_len=90),
                    "latex": _to_str(c.get("latex")),
                    "condition_or_unit": _to_str(c.get("condition_or_unit"), max_len=120, default="Standard units"),
                }
            )
    out["formula_cards"] = cards

    defs = []
    for d in _to_list(out.get("key_definitions"))[:16]:
        if isinstance(d, dict) and _to_str(d.get("term")) and _to_str(d.get("concise_definition")):
            defs.append(
                {
                    "term": _to_str(d.get("term"), max_len=100),
                    "concise_definition": _to_str(d.get("concise_definition"), max_len=360),
                }
            )
    out["key_definitions"] = defs
    out["high_yield_points"] = _to_str_list(out.get("high_yield_points"), max_items=18)
    out["mini_diagrams"] = [
        d for d in (_normalize_diagram_ref(dr) for dr in _to_list(out.get("mini_diagrams"))[:4]) if d
    ]
    out["quick_comparison_table"] = _normalize_table_block(out.get("quick_comparison_table"))
    out["extra_comparison_tables"] = [
        t for t in (_normalize_table_block(tb) for tb in _to_list(out.get("extra_comparison_tables"))[:2]) if t
    ]
    out["exam_traps_or_mnemonics"] = _to_str_list(out.get("exam_traps_or_mnemonics"), max_items=10)
    return out


_CPP_HEADER_FIX_RE = re.compile(
    r"(?m)^([ \t]*)#(iostream|iomanip|fstream|sstream|cmath|cstdlib|cstring|string|vector|map|set|algorithm|bits/stdc\+\+\.h|stdio\.h|stdlib\.h|math\.h|string\.h)\b"
)


def _heal_code_snippet(code: str) -> str:
    """Restore accidentally dropped `#include <header>` syntax in C/C++ snippets."""
    if not code:
        return code
    return _CPP_HEADER_FIX_RE.sub(r"\1#include <\2>", code)


def normalize_college_notes_dict(data: dict[str, Any]) -> dict[str, Any]:
    out = dict(data)
    out.setdefault("doc_type", "college_notes")

    meta = out.get("module_metadata")
    if isinstance(meta, dict):
        meta = dict(meta)
        meta["language_mode"] = _normalize_language(meta.get("language_mode"))
        meta["estimated_study_time_minutes"] = _to_int(
            meta.get("estimated_study_time_minutes"), default=45, min_val=1
        )
        meta["formula_cheat_sheet"] = [
            {
                "formula_name": _to_str(f.get("formula_name"), default="Formula"),
                "formula_latex": _to_str(f.get("formula_latex")),
                "variables_legend": _to_str(f.get("variables_legend"), default="-"),
                "when_to_use": _to_str(f.get("when_to_use"), default="Exam numericals"),
            }
            for f in _to_list(meta.get("formula_cheat_sheet"))
            if isinstance(f, dict) and _to_str(f.get("formula_latex"))
        ]
        out["module_metadata"] = meta

    out["syllabus_check_sheet"] = [
        {
            "item_id": _to_str(item.get("item_id"), default=f"CHK-{idx:02d}"),
            "topic_name": _to_str(item.get("topic_name"), default="Topic"),
            "subtopic_name": _to_str(item.get("subtopic_name"), default="Subtopic"),
            "scope_size": item.get("scope_size") if item.get("scope_size") in ("normal", "small") else "normal",
            "exam_priority": item.get("exam_priority") if item.get("exam_priority") in ("High", "Medium", "Low") else "High",
            "checked": bool(item.get("checked", False)),
        }
        for idx, item in enumerate(_to_list(out.get("syllabus_check_sheet")), start=1)
        if isinstance(item, dict)
    ]

    topics_out = []
    for raw_t in _to_list(out.get("topics")):
        if not isinstance(raw_t, dict):
            continue
        t = dict(raw_t)
        t["key_terms_glossary"] = _to_list(t.get("key_terms_glossary"))
        t["detailed_theory_sections"] = [
            {
                "heading": _to_str(s.get("heading"), default="Theory"),
                "explanation_latex": _to_str(s.get("explanation_latex")),
                "key_points": _to_str_list(s.get("key_points")),
            }
            for s in _to_list(t.get("detailed_theory_sections"))
            if isinstance(s, dict)
        ]
        t["diagram"] = _normalize_diagram_ref(t.get("diagram"))
        t["visual_graphs"] = [
            vg
            for idx_g, raw_vg in enumerate(_to_list(t.get("visual_graphs")), start=1)
            if (vg := _normalize_visual_graph(raw_vg, idx_g))
        ]
        t["interactive_maps"] = [
            im
            for idx_m, raw_im in enumerate(_to_list(t.get("interactive_maps")), start=1)
            if (im := _normalize_interactive_map(raw_im, idx_m))
        ]
        t["quick_recall"] = _normalize_quick_recall(t.get("quick_recall"))
        t["derivations"] = _to_list(t.get("derivations"))
        t["solved_numericals"] = _to_list(t.get("solved_numericals"))
        t["comparison_tables"] = _to_list(t.get("comparison_tables"))
        code_examples_out = []
        for ce in _to_list(t.get("code_examples")):
            if isinstance(ce, dict):
                cec = dict(ce)
                if isinstance(cec.get("code"), str):
                    cec["code"] = _heal_code_snippet(cec["code"])
                code_examples_out.append(cec)
        if t.get("code_examples") is not None:
            t["code_examples"] = code_examples_out
        slides_out = []
        for s_idx, sl in enumerate(_to_list(t.get("ppt_slides")), start=1):
            if not isinstance(sl, dict):
                continue
            slides_out.append(
                {
                    "slide_number_in_topic": _to_int(sl.get("slide_number_in_topic"), default=s_idx, min_val=1),
                    "slide_title": _to_str(sl.get("slide_title"), default=f"Slide {s_idx}"),
                    "slide_layout": sl.get("slide_layout") or "CONCEPT_BULLETS",
                    "bullets": _to_str_list(sl.get("bullets")),
                    "featured_equation_latex": _to_opt_str(sl.get("featured_equation_latex")),
                    "diagram": _normalize_diagram_ref(sl.get("diagram")),
                    "table_id_ref": _to_opt_str(sl.get("table_id_ref")),
                }
            )
        t["ppt_slides"] = slides_out
        topics_out.append(t)
    out["topics"] = topics_out
    out["possible_university_exam_questions"] = [
        {
            "question_number": _to_int(q.get("question_number"), default=idx, min_val=1),
            "marks": _to_int(q.get("marks"), default=7, min_val=5, max_val=7),
            "topic_covered": _to_str(q.get("topic_covered"), default="Core Topic"),
            "question_text_latex": _to_str(q.get("question_text_latex")),
            "expected_length_pages": _to_str(q.get("expected_length_pages"), default="1.5 - 2 pages"),
            "answer_structure_hints": _to_str_list(q.get("answer_structure_hints")),
        }
        for idx, q in enumerate(_to_list(out.get("possible_university_exam_questions")), start=1)
        if isinstance(q, dict)
    ]
    return out


_MATH_SPLIT_RE = re.compile(
    r"(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\))"
)

_LEGACY_SECTION_TITLE_MAP = {
    "very short answer questions": "2-Mark Concept & Analytical Questions",
    "short answer questions": "3-Mark Reasoning & Application Questions",
    "long answer questions": "5-Mark Detailed & Multi-Part Questions",
}


def _heal_literal_newlines(text: str) -> str:
    """Convert literal '\\n' escapes outside KaTeX math expressions into real newlines."""
    if not text or "\\n" not in text:
        return text
    parts = _MATH_SPLIT_RE.split(text)
    out: list[str] = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
        else:
            out.append(part.replace("\\r\\n", "\n").replace("\\n", "\n"))
    return "".join(out)


def _clean_latex_tabular(text: str) -> str:
    """Convert unsupported LaTeX \\begin{tabular}...\\end{tabular} blocks into clean text rows."""
    healed = _heal_literal_newlines(text)
    if not healed or "\\begin{tabular}" not in healed:
        return healed

    def _repl(match: re.Match[str]) -> str:
        body = match.group(1)
        body = re.sub(r"\\hline", "", body)
        body = re.sub(r"\\textbf\{([^}]*)\}", r"**\1**", body)
        rows = []
        for raw_row in re.split(r"\\\\", body):
            cells = [" ".join(c.strip().split()) for c in raw_row.split("&") if c.strip()]
            if cells:
                rows.append(" | ".join(cells))
        return "\n" + "\n".join(rows) + "\n"

    return re.sub(
        r"\\begin\{tabular\}\s*(?:\{[^}]*\})?([\s\S]*?)\\end\{tabular\}",
        _repl,
        healed,
    ).strip()


def _sanitize_section_label(title: str) -> str:
    cleaned = _heal_literal_newlines(title).strip()
    mapped = _LEGACY_SECTION_TITLE_MAP.get(cleaned.lower())
    return mapped or cleaned


def _heal_paper_text_tree(obj: Any) -> Any:
    if isinstance(obj, str):
        return _clean_latex_tabular(obj)
    if isinstance(obj, list):
        return [_heal_paper_text_tree(item) for item in obj]
    if isinstance(obj, dict):
        return {k: _heal_paper_text_tree(v) for k, v in obj.items()}
    return obj


def normalize_cbse_paper_dict(data: dict[str, Any]) -> dict[str, Any]:
    out = _heal_paper_text_tree(dict(data))
    out.setdefault("doc_type", "cbse_paper")
    meta = out.get("paper_metadata")
    if isinstance(meta, dict):
        meta = dict(meta)
        meta["class_level"] = _to_str(meta.get("class_level"), default="Class 10")
        meta["chapters_covered"] = _to_str_list(meta.get("chapters_covered")) or ["Chapter"]
        meta["general_instructions"] = [
            re.sub(
                r"(?i)\b(?:Very Short Answer \(VSA\)|Very Short Answer|Short Answer \(SA\)|Short Answer|Long Answer \(LA\)|Long Answer)\s+question\(s\)?",
                "question(s)",
                instr,
            )
            for instr in (_to_str_list(meta.get("general_instructions")) or ["All questions are compulsory."])
        ]
        out["paper_metadata"] = meta

    sections = []
    for sec in _to_list(out.get("sections")):
        if not isinstance(sec, dict):
            continue
        sec_copy = dict(sec)
        sec_copy["section_title"] = _sanitize_section_label(str(sec_copy.get("section_title") or ""))
        sec_copy["section_instructions"] = re.sub(
            r"(?i)\bAnswer the following questions? in about [^.]+\.?",
            "Attempt all questions cleanly with point-wise steps.",
            _to_str(sec_copy.get("section_instructions")),
        )
        qs = []
        for q in _to_list(sec_copy.get("questions")):
            if not isinstance(q, dict):
                continue
            qc = dict(q)
            if isinstance(qc.get("question_text_latex"), str):
                qc["question_text_latex"] = _clean_latex_tabular(qc["question_text_latex"])
            or_alt = qc.get("or_alternative")
            if isinstance(or_alt, dict):
                oc = dict(or_alt)
                if isinstance(oc.get("question_text_latex"), str):
                    oc["question_text_latex"] = _clean_latex_tabular(oc["question_text_latex"])
                qc["or_alternative"] = oc
            ms = qc.get("marking_scheme")
            if isinstance(ms, dict):
                msc = dict(ms)
                opt = _to_opt_str(msc.get("correct_option"))
                ans = _to_str(msc.get("final_answer_latex"))
                if opt and ans:
                    ans = re.sub(rf"^(?:\*\*)?{re.escape(opt)}(?:\*\*)?\s*[:\-—–]?\s*", "", ans).strip() or ans
                msc["final_answer_latex"] = ans
                qc["marking_scheme"] = msc
            subs = []
            for sq in _to_list(qc.get("case_study_sub_questions")):
                if not isinstance(sq, dict):
                    continue
                sqc = dict(sq)
                lbl = _to_str(sqc.get("sub_label"))
                for key in ("question_text_latex",):
                    val = _to_str(sqc.get(key))
                    if lbl and val:
                        val = re.sub(rf"^(?:\*\*)?{re.escape(lbl)}(?:\*\*)?\s*", "", val).strip() or val
                    sqc[key] = _clean_latex_tabular(val)
                sq_or = sqc.get("or_alternative")
                if isinstance(sq_or, dict):
                    sq_orc = dict(sq_or)
                    oval = _to_str(sq_orc.get("question_text_latex"))
                    if lbl and oval:
                        oval = re.sub(rf"^(?:\*\*)?{re.escape(lbl)}(?:\*\*)?\s*", "", oval).strip() or oval
                    sq_orc["question_text_latex"] = _clean_latex_tabular(oval)
                    sqc["or_alternative"] = sq_orc
                subs.append(sqc)
            if qc.get("case_study_sub_questions") is not None:
                qc["case_study_sub_questions"] = subs
            qs.append(qc)
        sec_copy["questions"] = qs
        sections.append(sec_copy)
    if out.get("sections") is not None:
        out["sections"] = sections
    out["interactive_map"] = _normalize_interactive_map(out.get("interactive_map"))
    return out


def normalize_and_validate(raw_json: str, model_cls: Type[TModel]) -> TModel:
    """Parse raw JSON, apply schema-specific normalizations, and validate via Pydantic."""
    data = parse_llm_json(raw_json)
    name = model_cls.__name__
    if name == "SchoolNotesDocument":
        data = normalize_school_notes_dict(data)
    elif name == "CheatSheetDocument":
        data = normalize_cheat_sheet_dict(data)
    elif name == "CollegeNotesDocument":
        data = normalize_college_notes_dict(data)
    elif name == "CollegeTopic":
        topics = normalize_college_notes_dict({"topics": [data]}).get("topics", [])
        data = topics[0] if topics else data
    elif name == "CbseQuestionPaperDocument":
        data = normalize_cbse_paper_dict(data)
    return model_cls.model_validate(data)

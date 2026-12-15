"""Deterministic syllabus subtopic extraction, PYQ question filtering, and unit-scope guards.

Keeps generated College / School notes strictly bounded to the student's entered unit
or chapter syllabus while matching relevant PYQs from multi-unit uploaded exam papers.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.schemas.college_notes import CollegeNotesDocument, CollegeTopic

_GENERIC_SYLLABUS_WORDS = {
    "unit",
    "chapter",
    "module",
    "section",
    "topic",
    "topics",
    "syllabus",
    "written",
    "review",
    "introduction",
    "overview",
    "concept",
    "concepts",
    "basics",
    "theory",
    "method",
    "methods",
    "algorithm",
    "algorithms",
    "search",
    "analysis",
    "implementation",
    "convergence",
    "numerical",
    "computation",
    "computations",
    "computer",
    "location",
    "roots",
    "root",
    "equation",
    "equations",
    "function",
    "functions",
    "unconstrained",
    "multivariate",
    "variable",
    "one",
    "two",
    "using",
    "with",
    "and",
    "the",
    "for",
    "from",
    "into",
    "theorem",
    "rule",
    "formula",
    "formulae",
    "problem",
    "problems",
    "part",
    "parts",
    "general",
    "compulsory",
}

_UNIT_HEADER_RE = re.compile(r"\bunit\s*[-:]?\s*(i{1,3}|iv|v|1|2|3|4|5)\b", re.I)
_ROMAN_TO_UNIT_NUM = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5"}
_MULTIWORD_METHOD_HINTS = (
    "taylor series",
    "rolle",
    "mean value",
    "approximations and errors",
    "data representation",
    "computer arithmetic",
    "loss of significance",
    "significant digits",
    "bisection",
    "newton-raphson",
    "newton method",
    "newton's method",
    "secant",
    "fibonacci",
    "golden section",
    "steepest descent",
    "nelder-mead",
    "nelder mead",
    "regula falsi",
    "false position",
    "fixed point",
    "lagrange interpolation",
    "divided difference",
    "finite difference",
    "gregory newton",
    "trapezoidal",
    "simpson",
    "romberg",
    "gaussian quadrature",
    "gauss elimination",
    "gauss seidel",
    "gauss jacobi",
    "cholesky",
    "lu decomposition",
    "power method",
    "spline",
    "picard",
    "modified euler",
    "euler",
    "runge-kutta",
    "rk4",
    "milne",
    "adams",
    "laplace",
    "liebmann",
    "heat equation",
    "wave equation",
)


def _norm_unit_label(raw: str) -> str | None:
    m = _UNIT_HEADER_RE.search(raw or "")
    if not m:
        return None
    val = m.group(1).lower()
    return _ROMAN_TO_UNIT_NUM.get(val, val)


def _split_top_level(text: str, delimiters: tuple[str, ...]) -> list[str]:
    """Split text by delimiter tokens only when outside parentheses/brackets."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in text:
        if ch in "([":
            depth += 1
        elif ch in ")]" and depth > 0:
            depth -= 1
        if depth == 0 and ch in delimiters:
            seg = "".join(buf).strip()
            if seg:
                parts.append(seg)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _split_conjunction_outside_parens(text: str) -> list[str]:
    """Split list items joined by ' and ' or ' & ' outside parentheses when item looks like a list."""
    # Preserve phrases like "Approximations and Errors..." or "Data representation and computer arithmetic"
    # only splitting when both sides name distinct theorems/methods or short phrases.
    parts: list[str] = []
    depth = 0
    start = 0
    i = 0
    lower = text.lower()
    while i < len(text):
        ch = text[i]
        if ch in "([":
            depth += 1
        elif ch in ")]" and depth > 0:
            depth -= 1
        elif depth == 0:
            if lower.startswith(" & ", i):
                parts.append(text[start:i].strip())
                i += 3
                start = i
                continue
            if lower.startswith(" and ", i):
                left = text[start:i].strip()
                right = text[i + 5 :].strip()
                # Split paired theorem/method lists ("Rolle's Theorem and Mean Value Theorem",
                # "Fibonacci search, Golden Section Search and Newton's method")
                split_triggers = (
                    "theorem",
                    "method",
                    "search",
                    "rule",
                    "sort",
                    "formula",
                    "algorithm",
                    "series",
                    "interpolation",
                    "equation",
                    "matrix",
                    "descent",
                )
                if (
                    len(left.split()) >= 2
                    and len(right.split()) >= 2
                    and (
                        any(t in left.lower() for t in split_triggers)
                        or any(t in right.lower() for t in split_triggers)
                    )
                ):
                    parts.append(left)
                    i += 5
                    start = i
                    continue
        i += 1
    rem = text[start:].strip()
    if rem:
        parts.append(rem)
    return [p for p in parts if p]


def extract_clean_syllabus_text(combined_text: str) -> str:
    """Return the syllabus portion without appended PYQ paper noise."""
    raw = (combined_text or "").strip()
    if not raw:
        return ""
    if "=== WRITTEN SYLLABUS" in raw:
        # Take everything from WRITTEN SYLLABUS onward until any non-syllabus block
        idx = raw.index("=== WRITTEN SYLLABUS")
        sub = raw[idx:]
        lines = sub.splitlines()
        if lines and lines[0].startswith("==="):
            lines = lines[1:]
        cleaned_lines: list[str] = []
        for ln in lines:
            if ln.strip().startswith("<verified_exam_questions_sequential") or ln.strip().startswith("=== END TERM"):
                break
            cleaned_lines.append(ln)
        return "\n".join(cleaned_lines).strip()
    return raw


def _keyword_stems(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
    stems: set[str] = set()
    for tok in tokens:
        if len(tok) < 4 or tok in _GENERIC_SYLLABUS_WORDS:
            continue
        stems.add(tok[:6] if len(tok) > 6 else tok)
    return stems


def _item_match_tokens(subtopic: str) -> set[str]:
    """Return distinctive identifying tokens for one syllabus subtopic."""
    cleaned = re.sub(r"\([^)]*\)", "", subtopic)
    tokens = [
        tok
        for tok in re.findall(r"[a-z0-9]+", cleaned.lower())
        if len(tok) >= 4 and tok not in _GENERIC_SYLLABUS_WORDS
    ]
    if not tokens:
        tokens = [
            tok
            for tok in re.findall(r"[a-z0-9]+", subtopic.lower())
            if len(tok) >= 4 and tok not in _GENERIC_SYLLABUS_WORDS
        ]
    return {t[:6] if len(t) > 6 else t for t in tokens}


def extract_syllabus_subtopics(syllabus_text: str) -> list[str]:
    """Deterministically decompose a student-entered syllabus into distinct subtopics/methods."""
    clean_text = extract_clean_syllabus_text(syllabus_text)
    if not clean_text or len(clean_text) > 8000:
        return []

    subtopics: list[str] = []
    seen_sigs: set[str] = set()

    for raw_line in clean_text.splitlines():
        line = re.sub(r"^[\s•*\-\d.)]+", "", raw_line).strip()
        if not line or line.startswith("==="):
            continue
        # Strip leading category prefixes like "Location of roots of equation: ..." while keeping context if needed
        segments = _split_top_level(line, (";", ","))
        expanded: list[str] = []
        for seg in segments:
            # Handle inline heading + colon (e.g. "Location of roots of equation: Bisection method (...)")
            if ":" in seg:
                prefix, rest = seg.split(":", 1)
                rest_parts = _split_top_level(rest, (",", ";"))
                for rp in rest_parts:
                    rp_clean = rp.strip().rstrip(".")
                    if rp_clean:
                        # Preserve domain context when subtopic name alone is ambiguous (e.g. "Newton's method" in optimization vs roots)
                        if "minimiz" in prefix.lower() and "minimiz" not in rp_clean.lower() and "newton" in rp_clean.lower():
                            expanded.append(f"{rp_clean} (one-variable minimization)")
                        else:
                            expanded.append(rp_clean)
            else:
                expanded.append(seg)

        for piece in expanded:
            for item in _split_conjunction_outside_parens(piece):
                item_clean = re.sub(r"^[\s•*\-]+", "", item).strip().rstrip(".")
                if len(item_clean) < 4:
                    continue
                sig_toks = sorted(_item_match_tokens(item_clean))
                if not sig_toks:
                    continue
                sig = "|".join(sig_toks)
                if "minimiz" in item_clean.lower():
                    sig += "|min"
                if sig in seen_sigs:
                    continue
                seen_sigs.add(sig)
                subtopics.append(item_clean)

    return subtopics[:20]


def _extract_method_phrases(text: str) -> set[str]:
    low = (text or "").lower()
    raw = {phrase for phrase in _MULTIWORD_METHOD_HINTS if phrase in low}
    # Canonicalize equivalent exam wording so syllabus names always match PYQ phrasing
    if raw & {"newton-raphson", "newton method", "newton's method"}:
        raw.add("newton_canonical")
    if raw & {"nelder-mead", "nelder mead"}:
        raw.add("nelder_canonical")
    if raw & {"loss of significance", "significant digits"}:
        raw.add("significance_canonical")
    if raw & {"runge-kutta", "rk4"}:
        raw.add("rk4_canonical")
    if "mean values theorem" in low or "mean value theorem" in low or "mean value" in raw:
        raw.add("mean_value_canonical")
    if "newton" in low and ("maximize" in low or "minimize" in low or "minimization" in low):
        raw.add("newton_canonical")
    return raw


def filter_pyq_questions_for_syllabus(
    questions: list[dict[str, Any]],
    syllabus_text: str,
    subject: str = "",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Filter uploaded PYQ questions into (matching_syllabus, off_syllabus) lists."""
    if not questions:
        return [], []
    clean_syllabus = extract_clean_syllabus_text(syllabus_text)
    if not clean_syllabus or len(clean_syllabus.strip()) < 15:
        return list(questions), []

    syl_stems = _keyword_stems(clean_syllabus)
    syl_phrases = _extract_method_phrases(clean_syllabus)
    syl_units = {
        _norm_unit_label(m.group(0))
        for m in _UNIT_HEADER_RE.finditer(f"{subject} {clean_syllabus}")
        if _norm_unit_label(m.group(0))
    }
    if not syl_stems and not syl_phrases:
        return list(questions), []

    # Detect distinct units present in the uploaded question paper (e.g., {"1", "2", "3", "4"})
    paper_units = {
        u
        for q in questions
        for u in (_norm_unit_label(str(q.get("unit") or "")),)
        if u
    }

    matched: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []

    for q in questions:
        q_surface = f"{q.get('topic_tag', '')} {q.get('question_text', '')}".lower()
        q_stems = _keyword_stems(q_surface)
        q_phrases = _extract_method_phrases(q_surface)
        q_unit = _norm_unit_label(str(q.get("unit") or ""))

        phrase_hits = syl_phrases & q_phrases
        stem_hits = syl_stems & q_stems
        # If question specifies a named method phrase NOT in syllabus phrases (e.g. "lagrange interpolation",
        # "modified euler", "runge-kutta", "cholesky", "romberg", "spline", "picard"), penalize it.
        off_phrases = q_phrases - syl_phrases
        has_competing_off_method = any(
            op not in clean_syllabus.lower()
            and op
            in (
                "lagrange interpolation",
                "divided difference",
                "finite difference",
                "gregory newton",
                "trapezoidal",
                "simpson",
                "romberg",
                "gaussian quadrature",
                "gauss elimination",
                "gauss seidel",
                "gauss jacobi",
                "cholesky",
                "lu decomposition",
                "power method",
                "spline",
                "picard",
                "modified euler",
                "runge-kutta",
                "rk4",
                "milne",
                "adams",
                "laplace",
                "liebmann",
                "heat equation",
                "wave equation",
            )
            for op in off_phrases
        )

        # Unit disambiguation: when a question carries an explicit non-matching unit tag (e.g. Unit-IV "Taylor ODE"
        # while syllabus is Unit-I), exclude unless syllabus actually asks for that unit or its distinctive phrase without conflict.
        unit_conflict = False
        if q_unit:
            if syl_units and q_unit not in syl_units:
                unit_conflict = True
            elif not syl_units and len(paper_units) >= 2 and q_unit in ("2", "3", "4", "5") and (
                "differential" in q_surface or "ode" in q_surface or "matrix" in q_surface or "integral" in q_surface or "divided" in q_surface
            ):
                unit_conflict = True

        # Lagrange Mean Value Theorem contains "lagrange" + "mean value" without "interpolation"
        score = len(phrase_hits) * 3 + len(stem_hits)
        is_match = (not unit_conflict) and (not has_competing_off_method) and (len(phrase_hits) >= 1 or len(stem_hits) >= 2 or (score >= 2 and "mean" in q_surface and "value" in q_surface))
        if is_match:
            matched.append(q)
        else:
            skipped.append(q)

    return matched, skipped


def filter_raw_pyq_text_for_syllabus(raw_pyq_text: str, syllabus_text: str) -> str:
    """Filter raw/unstructured PYQ text down to paragraphs overlapping the student's entered syllabus."""
    if not (raw_pyq_text or "").strip():
        return ""
    clean_syl = extract_clean_syllabus_text(syllabus_text)
    if not clean_syl or len(clean_syl) < 15:
        return raw_pyq_text

    syl_stems = _keyword_stems(clean_syl)
    syl_phrases = _extract_method_phrases(clean_syl)
    blocks = re.split(r"(?im)(?=^\s*(?:Q\s*\d+\b|UNIT\s*[-:]?\s*[IVX1-5]+\b|===))", raw_pyq_text)
    kept: list[str] = []
    for blk in blocks:
        text = blk.strip()
        if not text:
            continue
        low = text.lower()
        if (_extract_method_phrases(low) & syl_phrases) or len(_keyword_stems(low) & syl_stems) >= 2:
            kept.append(text)
    return "\n\n".join(kept).strip()


def topic_corpus_text(topic: "CollegeTopic") -> str:
    """Collect the taught content surface of a CollegeTopic for matching checks."""
    parts = [
        topic.topic_title,
        topic.textbook_definition,
        " ".join(f"{s.heading} {s.explanation_latex} {' '.join(s.key_points)}" for s in topic.detailed_theory_sections),
        " ".join(f"{d.title} {d.goal_statement}" for d in topic.derivations),
        " ".join(f"{n.problem_statement_latex} {n.final_answer_latex}" for n in topic.solved_numericals),
        " ".join(f"{c.title} {c.code}" for c in topic.code_examples),
    ]
    return " ".join(parts).lower()


def is_topic_on_syllabus(topic: "CollegeTopic", syllabus_text: str) -> bool:
    """Return True if a CollegeTopic aligns with the student's entered syllabus."""
    clean_syl = extract_clean_syllabus_text(syllabus_text)
    if not clean_syl or len(clean_syl) < 15:
        return True
    syl_stems = _keyword_stems(clean_syl)
    syl_phrases = _extract_method_phrases(clean_syl)
    title_surface = f"{topic.topic_title} " + " ".join(s.heading for s in topic.detailed_theory_sections)
    title_stems = _keyword_stems(title_surface)
    title_phrases = _extract_method_phrases(title_surface)
    if (title_phrases & syl_phrases) or (title_stems & syl_stems):
        return True
    # Also check full corpus stems before rejecting as off-syllabus
    corpus = topic_corpus_text(topic)
    return bool((_extract_method_phrases(corpus) & syl_phrases) or len(_keyword_stems(corpus) & syl_stems) >= 2)


def find_missing_syllabus_subtopics(doc: "CollegeNotesDocument", syllabus_text: str) -> list[str]:
    """Return requested syllabus subtopics/methods that are NOT actually taught inside doc.topics."""
    expected = extract_syllabus_subtopics(syllabus_text)
    if not expected:
        return []

    full_corpus = " ".join(topic_corpus_text(t) for t in doc.topics)
    corpus_stems = _keyword_stems(full_corpus)
    corpus_low = full_corpus.lower()

    missing: list[str] = []
    for sub in expected:
        sub_low = sub.lower()
        # Optimization Newton's method should appear in an optimization / minimization / extremum context too
        if "one-variable minimization" in sub_low or "minimiz" in sub_low:
            has_opt = any(tok in corpus_low for tok in ("minimiz", "maximiz", "unimodal", "fibonacci", "golden section", "f''(x)"))
            if not ("newton" in corpus_low and has_opt):
                missing.append(sub)
            continue

        # Named core methods must match specifically rather than via weak generic tokens
        matched_phrase = False
        for phrase in _MULTIWORD_METHOD_HINTS:
            if phrase in sub_low:
                # Special check for singular token aliases (e.g. 'rolle' -> 'rolle', 'nelder-mead' -> 'nelder')
                key = phrase.split()[0].split("-")[0]
                if phrase in corpus_low or (len(key) >= 5 and key in corpus_low):
                    matched_phrase = True
                else:
                    missing.append(sub)
                    matched_phrase = None
                break
        if matched_phrase is True:
            continue
        if matched_phrase is None:
            continue

        toks = _item_match_tokens(sub)
        if not toks:
            continue
        # Require at least half (or >=1 when single token) of item's distinctive stems in taught content
        hits = len(toks & corpus_stems)
        needed = 1 if len(toks) <= 2 else 2
        if hits < needed:
            missing.append(sub)

    return missing


def prune_off_syllabus_college_sections(
    doc: "CollegeNotesDocument",
    syllabus_text: str,
) -> None:
    """Deterministically strip off-syllabus topics, check-sheet items, formulas, and exam Qs."""
    clean_syl = extract_clean_syllabus_text(syllabus_text)
    if not clean_syl or len(clean_syl) < 15:
        return

    syl_stems = _keyword_stems(clean_syl)
    syl_phrases = _extract_method_phrases(clean_syl)

    def _text_matches(txt: str) -> bool:
        low = (txt or "").lower()
        return bool((_extract_method_phrases(low) & syl_phrases) or (_keyword_stems(low) & syl_stems))

    on_topics = [t for t in doc.topics if is_topic_on_syllabus(t, clean_syl)]
    if on_topics and len(on_topics) < len(doc.topics):
        doc.topics = on_topics
        for idx_t, top in enumerate(doc.topics, start=1):
            top.topic_id = f"TOP-{idx_t:02d}"

    on_checks = [
        c
        for c in doc.syllabus_check_sheet
        if _text_matches(f"{c.topic_name} {c.subtopic_name}")
    ]
    if on_checks and len(on_checks) < len(doc.syllabus_check_sheet):
        doc.syllabus_check_sheet = on_checks
        for idx_c, chk in enumerate(doc.syllabus_check_sheet, start=1):
            chk.item_id = f"CHK-{idx_c:02d}"

    on_formulas = [
        f
        for f in doc.module_metadata.formula_cheat_sheet
        if _text_matches(f"{f.formula_name} {f.when_to_use}")
    ]
    if on_formulas and len(on_formulas) < len(doc.module_metadata.formula_cheat_sheet):
        doc.module_metadata.formula_cheat_sheet = on_formulas

    on_exam_qs = [
        q
        for q in doc.possible_university_exam_questions
        if _text_matches(f"{q.topic_covered} {q.question_text_latex}")
    ]
    if on_exam_qs and len(on_exam_qs) < len(doc.possible_university_exam_questions):
        doc.possible_university_exam_questions = on_exam_qs
        for idx_q, pq in enumerate(doc.possible_university_exam_questions, start=1):
            pq.question_number = idx_q


__all__ = [
    "extract_clean_syllabus_text",
    "extract_syllabus_subtopics",
    "filter_pyq_questions_for_syllabus",
    "filter_raw_pyq_text_for_syllabus",
    "find_missing_syllabus_subtopics",
    "is_topic_on_syllabus",
    "prune_off_syllabus_college_sections",
]

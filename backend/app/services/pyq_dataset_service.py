"""Supabase PYQ & shared study dataset lookup and PDF/URL ingestion."""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Any, Optional

import fitz  # PyMuPDF

from app.core.supabase_client import get_supabase_admin
from app.services.edudel_service import _score_question_hardness

logger = logging.getLogger(__name__)

_INSTRUCTION_NOISE = (
    "general instructions",
    "all questions are compulsory",
    "all questions would be compulsory",
    "internal choice",
    "question paper consists of",
    "expected to attempt only one",
    "separate instructions are given",
    "maximum marks",
    "type questions carrying",
)

_STOP_WORDS = {
    "and",
    "the",
    "of",
    "in",
    "to",
    "for",
    "with",
    "on",
    "chapter",
    "unit",
    "part",
    "class",
    "introduction",
    "basic",
    "principles",
}


def normalize_key(value: str) -> str:
    """Normalize a subject or chapter label for deterministic dataset matching."""
    cleaned = re.sub(r"(?i)\b(?:chapter|ch|unit)[\s\-:]*\d+\b", " ", value or "")
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned.lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def _tokenize(value: str) -> set[str]:
    return {
        tok
        for tok in normalize_key(value).split()
        if len(tok) >= 3 and tok not in _STOP_WORDS
    }


def _subject_variants(subject: str) -> list[str]:
    base = normalize_key(subject)
    if not base:
        return []
    variants = [base]
    # Useful broader/narrower aliases for Board queries
    if base in {"physics", "chemistry", "biology"}:
        variants.append("science")
    elif base == "science":
        variants.extend(["physics", "chemistry", "biology"])
    elif base in {"math", "maths"}:
        variants.append("mathematics")
    elif base == "mathematics":
        variants.append("maths")
    return list(dict.fromkeys(variants))


def _infer_marks(question_text: str) -> Optional[int]:
    m = re.search(r"[\[(]\s*(\d{1,2})\s*(?:marks?|m)\s*[\])]", question_text, re.I)
    if not m:
        m = re.search(r"[\[(]\s*(\d{1,2})\s*[\])]\s*$", question_text)
    if not m:
        return None
    val = int(m.group(1))
    return val if 1 <= val <= 10 else None


def _infer_question_type(question_text: str) -> str:
    low = question_text.lower()
    if "assertion" in low and "reason" in low:
        return "Assertion-Reason"
    if any(tok in low for tok in ("case", "read the following", "based on the above", "passage")):
        return "Case-Based"
    if re.search(r"\(\s*[a-d]\s*\)\s+.*\(\s*[b-d]\s*\)", low) and len(question_text) < 280:
        return "MCQ"
    marks = _infer_marks(question_text)
    if marks == 1:
        return "MCQ / VSA"
    if marks in (4, 5):
        return "Long Answer"
    if "(i)" in low and "(ii)" in low:
        return "Multi-Part HOTS"
    return "Short / Conceptual"


def match_chapter_for_question(
    question_text: str,
    candidate_chapters: list[str] | None,
) -> str:
    """Assign the highest-overlap chapter name to a parsed question, if available."""
    chapters = [c.strip() for c in (candidate_chapters or []) if c and c.strip()]
    if not chapters:
        return "General"
    if len(chapters) == 1:
        return chapters[0]

    q_tokens = _tokenize(question_text)
    best_chapter = chapters[0]
    best_score = 0
    for ch in chapters:
        ch_tokens = _tokenize(ch)
        if not ch_tokens:
            continue
        overlap = len(q_tokens & ch_tokens)
        norm_ch = normalize_key(ch)
        if norm_ch and norm_ch in normalize_key(question_text):
            overlap += 3
        if overlap > best_score:
            best_score = overlap
            best_chapter = ch
    return best_chapter if best_score > 0 else "General"


def _compute_content_hash(
    class_level: int | None,
    subject_key: str,
    chapter_key: str,
    question_text: str,
) -> str:
    normalized_q = re.sub(r"\s+", " ", question_text.strip().lower())
    raw = f"{class_level or 'ug'}|{subject_key}|{chapter_key}|{normalized_q}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def parse_pyq_pdf_bytes(
    pdf_bytes: bytes,
    *,
    class_level: int | None,
    subject: str,
    chapter_names: list[str] | None = None,
    exam_year: int | None = None,
    source_url: str | None = None,
    source_label: str = "Board PYQ",
    board: str = "CBSE",
) -> list[dict[str, Any]]:
    """Extract, chapter-tag, and hardness-score individual questions from a PYQ PDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        raw_text = "\n".join(doc[i].get_text("text") for i in range(min(doc.page_count, 30)))
    finally:
        doc.close()

    sec_match = re.search(r"(?i)general\s+instructions[\s\S]{0,1800}?\bsection[\s\-:]+a\b", raw_text)
    if not sec_match:
        sec_match = re.search(r"(?i)\bsection[\s\-:]+a\b", raw_text)
    if sec_match:
        raw_text = raw_text[sec_match.end() :]

    cleaned_lines = [
        " ".join(line.split())
        for line in raw_text.splitlines()
        if line.strip() and line.strip().upper() not in ("P.T.O.", "OR")
    ]
    joined = "\n".join(cleaned_lines)
    parts = re.split(r"(?m)^\s*(?:Q\.?\s*)?(\d{1,2})\.(?:\s+|$)", joined)

    subject_key = normalize_key(subject) or "general"
    is_benchmark = class_level in (10, 12)
    rows: list[dict[str, Any]] = []
    seen_hashes: set[str] = set()

    for idx in range(1, len(parts) - 1, 2):
        qno = parts[idx]
        body = re.split(r"(?i)\n\s*section\s*[\-:]?\s*[a-e]\b", parts[idx + 1].strip())[0].strip()
        compact = " ".join(body.split())
        low = compact.lower()
        if len(compact) < 35 or any(noise in low for noise in _INSTRUCTION_NOISE):
            continue
        if sum(1 for ch in compact if "\u0900" <= ch <= "\u097f") > 5:
            continue

        chapter_name = match_chapter_for_question(compact, chapter_names)
        chapter_key = normalize_key(chapter_name) or "general"
        hardness = _score_question_hardness(compact)
        marks = _infer_marks(compact)
        qtype = _infer_question_type(compact)
        content_hash = _compute_content_hash(class_level, subject_key, chapter_key, compact)
        if content_hash in seen_hashes:
            continue
        seen_hashes.add(content_hash)

        rows.append(
            {
                "board": board,
                "class_level": class_level,
                "subject": subject.strip() or "General",
                "subject_key": subject_key,
                "chapter_name": chapter_name,
                "chapter_key": chapter_key,
                "exam_year": exam_year,
                "source_url": source_url,
                "source_label": f"{source_label} Q{qno}".strip(),
                "marks": marks,
                "question_type": qtype,
                "question_text": compact[:1800],
                "hardness_score": hardness,
                "is_board_benchmark": is_benchmark,
                "content_hash": content_hash,
            }
        )

    rows.sort(key=lambda item: (item["hardness_score"], len(item["question_text"])), reverse=True)
    return rows


def upsert_pyq_records(
    records: list[dict[str, Any]],
    *,
    supabase_client: Any = None,
) -> int:
    """Persist parsed PYQ records into Supabase `pyq_questions` idempotently."""
    if not records:
        return 0
    client = supabase_client if supabase_client is not None else get_supabase_admin()
    if client is None:
        logger.info("Supabase not configured; skipping %d PYQ dataset records.", len(records))
        return 0

    try:
        client.table("pyq_questions").upsert(records, on_conflict="content_hash").execute()
        return len(records)
    except Exception as exc:
        logger.warning("Failed to upsert %d PYQ records into Supabase: %s", len(records), exc)
        return 0


def ingest_pyq_pdf_bytes(
    pdf_bytes: bytes,
    *,
    class_level: int | None,
    subject: str,
    chapter_names: list[str] | None = None,
    exam_year: int | None = None,
    source_url: str | None = None,
    source_label: str = "Board PYQ",
    board: str = "CBSE",
    supabase_client: Any = None,
) -> dict[str, Any]:
    """Parse a PYQ PDF and save its chapter-tagged, hardness-scored questions."""
    records = parse_pyq_pdf_bytes(
        pdf_bytes,
        class_level=class_level,
        subject=subject,
        chapter_names=chapter_names,
        exam_year=exam_year,
        source_url=source_url,
        source_label=source_label,
        board=board,
    )
    saved = upsert_pyq_records(records, supabase_client=supabase_client)
    return {"parsed_count": len(records), "saved_count": saved, "records": records}


def _row_matches_chapters(row: dict[str, Any], target_chapters: list[str]) -> bool:
    if not target_chapters:
        return True
    row_key = normalize_key(str(row.get("chapter_key") or row.get("chapter_name") or ""))
    row_tokens = _tokenize(row_key)
    q_tokens = _tokenize(str(row.get("question_text") or ""))

    for ch in target_chapters:
        ch_key = normalize_key(ch)
        if not ch_key:
            continue
        if row_key and (ch_key == row_key or ch_key in row_key or row_key in ch_key):
            return True
        ch_tokens = _tokenize(ch_key)
        if ch_tokens and (len(ch_tokens & row_tokens) >= 1 or len(ch_tokens & q_tokens) >= min(2, len(ch_tokens))):
            return True
    return False


def _query_subject_rows(
    client: Any,
    *,
    class_level: int,
    subject: str,
    fetch_limit: int = 80,
) -> list[dict[str, Any]]:
    variants = _subject_variants(subject)
    if not variants:
        return []
    try:
        query = (
            client.table("pyq_questions")
            .select(
                "chapter_name,chapter_key,exam_year,source_label,marks,question_type,question_text,hardness_score"
            )
            .eq("class_level", class_level)
        )
        if len(variants) == 1:
            query = query.eq("subject_key", variants[0])
        else:
            query = query.in_("subject_key", variants)
        resp = query.order("hardness_score", desc=True).limit(fetch_limit).execute()
        return list(getattr(resp, "data", None) or [])
    except Exception as exc:
        logger.warning("PYQ dataset query failed for Class %s %s: %s", class_level, subject, exc)
        return []


def fetch_dataset_pyq_exemplars(
    *,
    class_level: int | None,
    subject: str,
    chapter_names: list[str] | None = None,
    difficulty: str = "Board-Level",
    limit: int = 8,
    supabase_client: Any = None,
) -> str:
    """Return chapter-matched hardest PYQs for Class 10/12, or board rigor calibration for Classes 6-9/11."""
    if class_level is None or not (6 <= class_level <= 12):
        return ""

    client = supabase_client if supabase_client is not None else get_supabase_admin()
    if client is None:
        return ""

    chapters = [c.strip() for c in (chapter_names or []) if c and c.strip()]

    if class_level in (10, 12):
        rows = _query_subject_rows(client, class_level=class_level, subject=subject, fetch_limit=100)
        if not rows:
            return ""
        matched = [r for r in rows if _row_matches_chapters(r, chapters)]
        if not matched:
            return ""
        matched.sort(key=lambda r: int(r.get("hardness_score") or 0), reverse=True)
        selected = matched[:limit]

        lines = [
            f"SAVED CBSE CLASS {class_level} HARDEST CHAPTER-MATCHED PYQ DATASET ({subject} | Difficulty: {difficulty}):",
            "Ground both study material depth and paper questions in these verified hardest board questions strictly from the student's selected chapters:",
        ]
        for r in selected:
            ch = r.get("chapter_name") or "General"
            src = r.get("source_label") or f"CBSE {r.get('exam_year') or 'PYQ'}"
            qtype = r.get("question_type") or "Subjective"
            marks_str = f" | {r['marks']}M" if r.get("marks") else ""
            hard = int(r.get("hardness_score") or 0)
            lines.append(f"- [{ch} | {src} | {qtype}{marks_str} | Rigor {hard}] {str(r.get('question_text', ''))[:320]}")
        return "\n".join(lines)

    # Non-board classes (6-9, 11): calibrate cognitive rigor & framing style from Class 10/12 board papers
    # without leaking higher-class syllabus topics.
    benchmark_class = 12 if class_level == 11 else 10
    bench_rows = _query_subject_rows(
        client, class_level=benchmark_class, subject=subject, fetch_limit=30
    )
    if not bench_rows:
        return ""

    scores = [int(r.get("hardness_score") or 0) for r in bench_rows]
    top_hardness = max(scores)
    type_counts: dict[str, int] = {}
    for r in bench_rows:
        qt = str(r.get("question_type") or "Subjective")
        type_counts[qt] = type_counts.get(qt, 0) + 1
    dominant_types = ", ".join(
        f"{k} ({v})" for k, v in sorted(type_counts.items(), key=lambda kv: kv[1], reverse=True)[:4]
    )
    selected_str = ", ".join(chapters) if chapters else "the uploaded chapters"

    return "\n".join(
        [
            f"BOARD PYQ DIFFICULTY CALIBRATION FOR CLASS {class_level} ({subject} | Benchmark: Class {benchmark_class} Dataset | Peak Rigor: {top_hardness}):",
            f"- Question Style Mix Observed in Board Papers: {dominant_types}.",
            f"- STRICT SYLLABUS GUARDRAIL: Keep 100% of concepts, definitions, numericals, and derivations strictly inside Class {class_level}'s selected chapters ({selected_str}). Do NOT import Class {benchmark_class} topics.",
            "- Match board-paper cognitive demand using multi-step '(a)/(b)' reasoning, real-life experimental setups, assertion-reason traps, and tricky competency numericals framed inside this class's syllabus.",
        ]
    )

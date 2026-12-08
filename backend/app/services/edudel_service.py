"""Live & disk-cached Delhi DoE / Edudel (edustud.nic.in) 3-Year Question Paper Pattern Fetcher.

Inspects official Practice Papers & Sample Question Papers published across recent
3 academic cycles (`2025-26`, `2024-25`, `2022-24`) on `edustud.nic.in` for
Classes 6-12 and extracts authentic competency/question-framing exemplars strictly
as stylistic & structural reference for School Question Papers.
"""

from __future__ import annotations

import json
import re
import ssl
import tempfile
import time
from pathlib import Path

import fitz
import httpx

_EDUDEL_CACHE_DIR = Path(tempfile.gettempdir()) / "topio_edudel_cache"
_PORTAL_BASE = "https://edustud.nic.in/edu/"
_PORTAL_INDEX_URLS: tuple[tuple[str, str], ...] = (
    ("2025-26", "https://edustud.nic.in/edu/PracticePaper25_26.html"),
    ("2024-25", "https://edustud.nic.in/edu/PracticePaper24_25.html"),
    ("2022-24", "https://edustud.nic.in/edu/SampleQuestionPapers.html"),
)
_CACHE_TTL_SECONDS = 24 * 3600

_SUBJECT_ALIASES: dict[str, tuple[str, ...]] = {
    "science": ("science", "sci"),
    "mathematics": ("math", "maths", "mathematics"),
    "maths": ("math", "maths", "mathematics"),
    "social science": ("socialscience", "social", "sst"),
    "english": ("english", "eng"),
    "physics": ("physics", "physiocs", "phy"),
    "chemistry": ("chemistry", "chem"),
    "biology": ("biology", "bio"),
    "computer science": ("computerscience", "cs"),
    "informatics practices": ("informaticspractices", "ip"),
    "economics": ("economics", "eco"),
    "accountancy": ("accountancy", "acc"),
    "business studies": ("bstudy", "businessstudies", "bst"),
    "history": ("history", "hist"),
    "geography": ("geography", "geo"),
    "political science": ("polscience", "political"),
    "sociology": ("sociology", "soc"),
}

# Verified 3-year DoE/Edudel + CBSE benchmark characteristics (offline baseline + live exemplars)
_BASELINE_3YR_PATTERN_SUMMARY = (
    "Recent 3-year DoE (Edudel) & Official CBSE (2026-27) Competency Pattern Benchmarks:\n"
    "1. Section A MCQs (50%+ competency): include multi-statement evaluation ('(a)...(d)'), Statement I/II analysis, "
    "Match Column I with Column II tables, chronological order, data-table interpretation, and Assertion-Reason traps — never trivial 1-word recall.\n"
    "2. Clean Section Structure & Sub-Mark Clarity: NEVER title sections 'Very Short Answer / Short Answer / Long Answer Questions'. "
    "Use explicit sub-part mark breakdowns (e.g., '(1+2=3)', '(1+2+2=5)', '(a) ... (1 mark)').\n"
    "3. Exact 1:1 Mark-to-Point Fairness: NEVER ask 3+ states/reasons/points inside a 1-mark question or (1 mark) sub-part. "
    "Allocate 1 mark per point (e.g., 3 states = 3M [1+1+1], 2 ways = 2M [1+1]) and split Teacher Marking Scheme steps per point for clean partial credit.\n"
    "4. Section E (4M Case-Based Questions): provide a concrete 90-140 word passage or data table "
    "with sub-parts (i) 1M, (ii) 1M, and (iii) 2M (with OR internal choice).\n"
    "5. Social Science (087) / Geography 2026-27 Style: include scenario shifts (e.g., farmer crop choices, resource planning, drought-prone conservation, multi-purpose dams, minerals/energy belts, industrial pollution control), table comparisons, and source-based questions.\n"
    "6. Hardest CBSE STEM HOTS Traps: for Physics include combined lens/mirror & mixed series-parallel resistor circuits; "
    "for Chemistry include multi-step carbon conversion chains (Ethanol->Ethene->Ethanoic Acid) & redox/displacement observations; "
    "for Biology include dihybrid F2 count calculations (e.g., 1600 seeds) & reflex arc/placenta/ozone chemical equations."
)


def _subject_tokens(subject: str) -> tuple[str, ...]:
    cleaned = re.sub(r"[^a-z0-9]+", " ", (subject or "").lower()).strip()
    if cleaned in _SUBJECT_ALIASES:
        return _SUBJECT_ALIASES[cleaned]
    words = tuple(w for w in cleaned.split() if len(w) >= 3)
    return words or ("science",)


def _fetch_portal_index_cached(session_label: str, url: str) -> list[str]:
    _EDUDEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    idx_file = _EDUDEL_CACHE_DIR / f"index_{re.sub(r'[^a-z0-9]', '_', session_label)}.json"
    if idx_file.exists() and (time.time() - idx_file.stat().st_mtime) < _CACHE_TTL_SECONDS:
        try:
            data = json.loads(idx_file.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [str(x) for x in data]
        except Exception:
            pass

    ctx = ssl.create_default_context()
    try:
        with httpx.Client(verify=ctx, timeout=5.0, follow_redirects=True) as client:
            resp = client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                links = re.findall(r'href=["\']([^"\']+\.pdf)["\']', resp.text, re.I)
                idx_file.write_text(json.dumps(links), encoding="utf-8")
                return links
    except Exception:
        # Fallback retry without custom TLS strictness only if institutional cert chain lacks intermediate
        try:
            with httpx.Client(verify=False, timeout=5.0, follow_redirects=True) as client:
                resp = client.get(url, headers={"User-Agent": "Mozilla/5.0"})
                if resp.status_code == 200:
                    links = re.findall(r'href=["\']([^"\']+\.pdf)["\']', resp.text, re.I)
                    idx_file.write_text(json.dumps(links), encoding="utf-8")
                    return links
        except Exception:
            pass
    return []


def _score_question_hardness(text: str) -> int:
    """Rank Edudel questions so the hardest competency/HOTS stems rise to the top."""
    low = text.lower()
    score = 0
    if any(
        tok in low
        for tok in (
            "in an experiment",
            "case",
            "based on the above",
            "observe",
            "table",
            "graph",
            "circuit",
            "crossed",
            "ratio",
            "f1",
            "f2",
        )
    ):
        score += 6
    if ("(i)" in low and "(ii)" in low) or ("(a)" in low and "(b)" in low) or "attempt either" in low:
        score += 5
    if "assertion" in low and "reason" in low:
        score += 4
    if any(
        tok in low
        for tok in (
            "calculate",
            "find the",
            "percentage",
            "derive",
            "balanced chemical",
            "ray diagram",
            "electron dot",
            "explain why",
            "justify",
            "evaluate",
            "predict",
            "mechanism",
            "differentiate",
        )
    ):
        score += 4
    if len(text) >= 180:
        score += 2
    if len(text) < 85 and low.startswith(("define ", "what is ", "name the ")) and "(i)" not in low:
        score -= 5
    return score


def _extract_question_samples_from_pdf(
    pdf_bytes: bytes,
    session_label: str,
    *,
    hardest_only: bool = True,
) -> list[tuple[int, str]]:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        raw_text = "\n".join(doc[i].get_text("text") for i in range(min(doc.page_count, 18)))
    finally:
        doc.close()

    # Jump past General Instructions to Section A when present so we extract real question stems
    # Use the LAST occurrence or match after "General Instructions" so instructions summarizing sections aren't matched.
    sec_match = re.search(r"(?i)general\s+instructions[\s\S]{0,1800}?\bsection[\s\-:]+a\b", raw_text)
    if not sec_match:
        sec_match = re.search(r"(?i)\bsection[\s\-:]+a\b", raw_text)
    if sec_match:
        raw_text = raw_text[max(0, sec_match.end() - 12) :]

    cleaned_lines = [
        " ".join(line.split())
        for line in raw_text.splitlines()
        if line.strip() and line.strip().upper() not in ("P.T.O.", "OR")
    ]
    joined = "\n".join(cleaned_lines)
    instruction_noise = (
        "general instructions",
        "all questions are compulsory",
        "all questions would be compulsory",
        "internal choice",
        "question paper consists of",
        "expected to attempt only one",
        "separate instructions are given",
        "maximum marks",
        "would have",
        "type questions carrying",
    )

    # Split cleanly even when question numbers (e.g. "8.\nAssertion...") sit on their own line
    parts = re.split(r"(?m)^\s*(?:Q\.?\s*)?(\d{1,2})\.(?:\s+|$)", joined)
    scored: list[tuple[int, str]] = []
    for i in range(1, len(parts) - 1, 2):
        qno = parts[i]
        body = parts[i + 1].strip()
        # Trim at next section banner if present inside tail
        body = re.split(r"(?i)\n\s*section\s*[\-:]?\s*[a-e]\b", body)[0].strip()
        compact = " ".join(body.split())
        low = compact.lower()
        if len(compact) < 40 or any(noise in low for noise in instruction_noise):
            continue
        # Skip Hindi / Devanagari lines if a bilingual paper slipped through
        if sum(1 for ch in compact if "\u0900" <= ch <= "\u097f") > 5:
            continue
        hardness = _score_question_hardness(compact)
        scored.append((hardness, f"[{session_label} Q{qno}] {compact[:290]}"))

    if hardest_only:
        scored.sort(key=lambda item: (item[0], len(item[1])), reverse=True)
    return scored[:10]


def fetch_edudel_pattern_context(
    *,
    class_level: int | None,
    subject: str,
    difficulty: str = "Board-Level",
) -> str:
    """Return curated 3-year DoE/Edudel pattern guidance + hardest cached/live question stems.

    Only applies to School classes (6-12). Runs with strict short timeouts & disk caching so
    offline/unmatched subjects seamlessly retain verified 3-year Edudel/CBSE rules cleanly.
    """
    if class_level is None or not (6 <= class_level <= 12):
        return ""

    _EDUDEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_subj = re.sub(r"[^a-z0-9]+", "_", (subject or "general").lower()).strip("_")
    diff_key = re.sub(r"[^a-z0-9]+", "_", (difficulty or "board").lower()).strip("_")
    cache_path = _EDUDEL_CACHE_DIR / f"v2_hardest_cl{class_level}_{safe_subj}_{diff_key}.txt"

    if cache_path.exists() and (time.time() - cache_path.stat().st_mtime) < _CACHE_TTL_SECONDS:
        cached = cache_path.read_text(encoding="utf-8").strip()
        if cached:
            return cached

    tokens = _subject_tokens(subject)
    class_marker = f"/{class_level}/"
    alt_marker = f"_{class_level}_"
    scored_samples: list[tuple[int, str]] = []
    max_pdfs_per_session = 2 if difficulty == "Board-Level" else 1

    for session_label, portal_url in _PORTAL_INDEX_URLS:
        links = _fetch_portal_index_cached(session_label, portal_url)
        matched_urls: list[str] = []
        for href in links:
            low = href.lower()
            if "hindi" in low or "_hm" in low or "urdu" in low or "sanskrit" in low or "punjabi" in low:
                continue
            if "social" in low and "social" not in tokens:
                continue
            if "computer" in low and "computer" not in tokens and "cs" not in tokens:
                continue
            if "political" in low and "political" not in tokens:
                continue
            if class_marker not in low and alt_marker not in low and f"/{class_level}" not in low:
                continue
            if any(tok in low for tok in tokens):
                full_url = href if href.startswith("http") else f"{_PORTAL_BASE}{href.lstrip('/')}"
                matched_urls.append(full_url)

        for pdf_url in matched_urls[:max_pdfs_per_session]:
            try:
                with httpx.Client(verify=False, timeout=12.0, follow_redirects=True) as client:
                    pr = client.get(pdf_url, headers={"User-Agent": "Mozilla/5.0"})
                    if pr.status_code == 200 and pr.content.startswith(b"%PDF"):
                        scored_samples.extend(
                            _extract_question_samples_from_pdf(
                                pr.content,
                                session_label,
                                hardest_only=(difficulty == "Board-Level"),
                            )
                        )
            except Exception:
                continue

    if scored_samples:
        if difficulty == "Board-Level":
            scored_samples.sort(key=lambda item: (item[0], len(item[1])), reverse=True)
        seen_stems: set[str] = set()
        top_stems: list[str] = []
        for _, sample in scored_samples:
            key = sample[:80].lower()
            if key in seen_stems:
                continue
            seen_stems.add(key)
            top_stems.append(sample)
            if len(top_stems) >= 12:
                break

        exemplars_block = "\n".join(f"- {s}" for s in top_stems)
        rigor_note = (
            "HARDEST Board-Level DoE / Edudel (edustud.nic.in) Exemplar Stems "
            "(Emulate this EXACT HOTS difficulty, multi-statement MCQs, Assertion-Reason traps, quantitative calculations, and multi-subpart rigor — keep ALL tested concepts strictly within <chapter_pdfs>):"
            if difficulty == "Board-Level"
            else "Live Delhi DoE / Edudel (edustud.nic.in) Reference Stems (Use strictly for phrasing/style — keep topics strictly within <chapter_pdfs>):"
        )
        combined = f"{_BASELINE_3YR_PATTERN_SUMMARY}\n\n{rigor_note}\n{exemplars_block}"
        try:
            cache_path.write_text(combined, encoding="utf-8")
        except Exception:
            pass
        return combined

    return _BASELINE_3YR_PATTERN_SUMMARY

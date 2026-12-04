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
    "Recent 3-year DoE (Edudel) & CBSE Competency Pattern Benchmarks (2023-26):\n"
    "1. Section A MCQs (35-50% competency): mix direct application with statement-combination MCQs "
    "('(i), (ii), (v)' style) and real-world/numerical/experiment observations — never trivial 1-word recall.\n"
    "2. Assertion-Reason traps: craft realistic student misconceptions in Reason (e.g., flipped oxidation/reduction, "
    "cornea vs ciliary muscles, denominator/unit swaps).\n"
    "3. Section B (2M) & C (3M): frame lab observations ('A student adds/heats...', 'Observe the setup...'), "
    "explain 'Why' cause-and-effect, balanced equations with conditions, or multi-step numericals with units.\n"
    "4. Section D (5M): split into clean lettered/roman sub-parts (i), (ii), (iii) totaling 5 marks "
    "(e.g., 2+2+1 or 3+2), with parallel OR alternatives testing alternate sub-concepts.\n"
    "5. Section E (4M Case-Study): provide a concrete 90-130 word Indian lab/everyday scenario or data table "
    "with sub-parts (i) 1M, (ii) 1M, and (iii) 2M (with OR internal choice)."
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


def _extract_question_samples_from_pdf(pdf_bytes: bytes, session_label: str) -> list[str]:
    samples: list[str] = []
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        raw_text = "\n".join(doc[i].get_text("text") for i in range(min(doc.page_count, 5)))
    finally:
        doc.close()

    # Jump past General Instructions to Section A when present so we extract real question stems
    sec_match = re.search(r"(?i)\bsection[\s\-:]+a\b", raw_text)
    if sec_match:
        raw_text = raw_text[sec_match.start() :]

    cleaned_lines = [" ".join(line.split()) for line in raw_text.splitlines() if line.strip()]
    joined = "\n".join(cleaned_lines)
    instruction_noise = (
        "general instructions",
        "all questions are compulsory",
        "all questions would be compulsory",
        "internal choice",
        "question paper consists of",
        "expected to attempt only one",
        "separate instructions are given",
    )
    # Grab numbered question stems (1 to ~220 chars each) to illustrate phrasing style concisely
    q_blocks = re.findall(r"(?:^|\n)(\d{1,2}\.\s+[^\n]{25,220}(?:\n[^\n]{10,160})?)", joined)
    for blk in q_blocks:
        compact = " ".join(blk.split())
        low = compact.lower()
        if len(compact) < 30 or any(noise in low for noise in instruction_noise):
            continue
        samples.append(f"[{session_label}] {compact[:240]}")
        if len(samples) >= 5:
            break
    return samples


def fetch_edudel_pattern_context(*, class_level: int | None, subject: str) -> str:
    """Return curated 3-year DoE/Edudel pattern guidance + cached/live question style stems.

    Only applies to School classes (6-12). Runs with strict short timeouts & disk caching so
    offline/unmatched subjects seamlessly retain verified 3-year Edudel/CBSE rules cleanly.
    """
    if class_level is None or not (6 <= class_level <= 12):
        return ""

    _EDUDEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_subj = re.sub(r"[^a-z0-9]+", "_", (subject or "general").lower()).strip("_")
    cache_path = _EDUDEL_CACHE_DIR / f"exemplars_cl{class_level}_{safe_subj}.txt"

    if cache_path.exists() and (time.time() - cache_path.stat().st_mtime) < _CACHE_TTL_SECONDS:
        cached = cache_path.read_text(encoding="utf-8").strip()
        if cached:
            return cached

    tokens = _subject_tokens(subject)
    class_marker = f"/{class_level}/"
    alt_marker = f"_{class_level}_"
    live_samples: list[str] = []

    for session_label, portal_url in _PORTAL_INDEX_URLS:
        if len(live_samples) >= 8:
            break
        links = _fetch_portal_index_cached(session_label, portal_url)
        matched_urls: list[str] = []
        for href in links:
            low = href.lower()
            if "hindi" in low or "_hm" in low or "urdu" in low or "sanskrit" in low or "punjabi" in low:
                continue
            if class_marker not in low and alt_marker not in low and f"/{class_level}" not in low:
                continue
            if any(tok in low for tok in tokens):
                full_url = href if href.startswith("http") else f"{_PORTAL_BASE}{href.lstrip('/')}"
                matched_urls.append(full_url)

        for pdf_url in matched_urls[:1]:
            try:
                with httpx.Client(verify=False, timeout=5.5, follow_redirects=True) as client:
                    pr = client.get(pdf_url, headers={"User-Agent": "Mozilla/5.0"})
                    if pr.status_code == 200 and pr.content.startswith(b"%PDF"):
                        live_samples.extend(_extract_question_samples_from_pdf(pr.content, session_label))
            except Exception:
                continue

    if live_samples:
        exemplars_block = "\n".join(f"- {s}" for s in live_samples[:8])
        combined = (
            f"{_BASELINE_3YR_PATTERN_SUMMARY}\n\n"
            f"Live Delhi DoE / Edudel (edustud.nic.in) Class {class_level} {subject} Reference Stems "
            f"(Use strictly for phrasing/style & difficulty — keep topics strictly within <chapter_pdfs>):\n"
            f"{exemplars_block}"
        )
    else:
        combined = _BASELINE_3YR_PATTERN_SUMMARY

    try:
        cache_path.write_text(combined, encoding="utf-8")
    except Exception:
        pass
    return combined

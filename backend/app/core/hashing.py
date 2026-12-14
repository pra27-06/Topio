"""Deterministic SHA-256 request hashing for zero-cost repeat generation caching."""

from __future__ import annotations

import hashlib
import json
from typing import Optional

from app.schemas.common import GenerationMode, OutputKind, OutputLanguage


def compute_request_hash(
    *,
    input_pdf_hashes: list[str],
    mode: GenerationMode | str,
    class_level: Optional[int],
    subject: str,
    language: OutputLanguage | str,
    output_kind: OutputKind | str,
    blueprint_id: Optional[str] = None,
    difficulty: Optional[str] = None,
    reference_paper_hashes: Optional[list[str]] = None,
    map_chapters: Optional[list[str]] = None,
    university: Optional[str] = None,
    branch: Optional[str] = None,
    semester: Optional[str] = None,
    unit_code: Optional[str] = None,
) -> str:
    """Compute canonical SHA-256 cache key independent of PDF order or whitespace."""
    mode_val = mode.value if isinstance(mode, GenerationMode) else str(mode)
    lang_val = language.value if isinstance(language, OutputLanguage) else str(language)
    kind_val = output_kind.value if isinstance(output_kind, OutputKind) else str(output_kind)

    # Cheat sheet is ALWAYS Simple English regardless of notes language toggle
    effective_language = "Simple English" if kind_val == OutputKind.CHEAT_SHEET.value else lang_val
    clean_pyq_hashes = sorted(h.strip().lower() for h in (reference_paper_hashes or []) if h and h.strip())
    clean_map_chapters = sorted(m.strip().lower() for m in (map_chapters or []) if m and m.strip())
    college_scope = {
        k: v.strip().lower()
        for k, v in (
            ("university", university or ""),
            ("branch", branch or ""),
            ("semester", semester or ""),
            ("unit_code", unit_code or ""),
        )
        if v and v.strip()
    }

    payload = {
        "pdf_hashes": sorted(h.strip().lower() for h in input_pdf_hashes),
        "mode": mode_val,
        "class_level": class_level,
        "subject": subject.strip().lower(),
        "language": effective_language,
        "output_kind": kind_val,
        "blueprint_id": (blueprint_id or "").strip() or None,
        "difficulty": (difficulty or "").strip() or None,
        **({"pyq_hashes": clean_pyq_hashes} if clean_pyq_hashes else {}),
        **({"map_chapters": clean_map_chapters} if clean_map_chapters else {}),
        **({"college_scope": college_scope} if college_scope else {}),
        **(
            {"sheet_version": "v4_a4_full_balanced"}
            if kind_val == OutputKind.CHEAT_SHEET.value
            else {"deck_version": "v7_college_granular_aistudio"}
            if kind_val == OutputKind.COLLEGE_NOTES.value
            else {"deck_version": "v3_demo_ppt"}
            if kind_val == OutputKind.SCHOOL_NOTES.value
            else {"paper_version": "v4_cbse_087_fair_newlines"}
            if kind_val == OutputKind.CBSE_PAPER.value
            else {}
        ),
    }
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

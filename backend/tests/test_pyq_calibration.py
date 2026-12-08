from __future__ import annotations

import io
from unittest.mock import patch

import fitz
from fastapi.testclient import TestClient

from app.core.auth import AuthenticatedUser, get_current_user
from app.core.hashing import compute_request_hash
from app.main import app
from app.schemas.common import GenerationMode, OutputKind, OutputLanguage
from app.schemas.generation import ChapterInput, GenerateRequest
from app.services.llm.prompts.cbse_and_college import build_college_user_prompt
from app.services.llm.prompts.school_notes import build_school_notes_user_prompt


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 80), text)
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def test_request_hash_backward_compatible_and_sensitive_to_pyq() -> None:
    base_hash = compute_request_hash(
        input_pdf_hashes=["abc123"],
        mode=GenerationMode.COLLEGE_UG,
        class_level=None,
        subject="OOPS",
        language=OutputLanguage.HINGLISH,
        output_kind=OutputKind.COLLEGE_NOTES,
    )
    same_empty = compute_request_hash(
        input_pdf_hashes=["abc123"],
        mode=GenerationMode.COLLEGE_UG,
        class_level=None,
        subject="OOPS",
        language=OutputLanguage.HINGLISH,
        output_kind=OutputKind.COLLEGE_NOTES,
        reference_paper_hashes=[],
    )
    with_pyq = compute_request_hash(
        input_pdf_hashes=["abc123"],
        mode=GenerationMode.COLLEGE_UG,
        class_level=None,
        subject="OOPS",
        language=OutputLanguage.HINGLISH,
        output_kind=OutputKind.COLLEGE_NOTES,
        reference_paper_hashes=["pyq_sha_1"],
    )
    assert base_hash == same_empty
    assert with_pyq != base_hash


def test_college_prompt_includes_pyq_only_when_provided() -> None:
    without_pyq = build_college_user_prompt(
        syllabus_or_chapter_text="Unit 3: Classes and Objects",
        language_mode="Hinglish",
        subject_name="OOPS",
    )
    assert "<previous_year_question_paper_reference>" not in without_pyq

    with_pyq = build_college_user_prompt(
        syllabus_or_chapter_text="Unit 3: Classes and Objects",
        language_mode="Hinglish",
        subject_name="OOPS",
        reference_paper_text="Q1 (10 Marks): Explain polymorphism with virtual functions in C++.",
    )
    assert "<previous_year_question_paper_reference>" in with_pyq
    assert "polymorphism with virtual functions" in with_pyq

    school_with_pyq = build_school_notes_user_prompt(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Chapter 1: Chemical Reactions",
        reference_paper_text="Q14 Case-Based: 1600 pea seeds dihybrid cross ratio.",
    )
    assert "<previous_year_question_paper_reference>" in school_with_pyq
    assert "1600 pea seeds" in school_with_pyq


def test_generate_request_accepts_optional_pyq() -> None:
    req = GenerateRequest(
        mode=GenerationMode.COLLEGE_UG,
        class_level=None,
        subject="OOPS",
        language=OutputLanguage.HINGLISH,
        output_kind=OutputKind.COLLEGE_NOTES,
        input_pdf_hashes=["abc123"],
        chapters=[ChapterInput(name="Unit 3", content="Classes, Objects, Inheritance")],
    )
    assert req.reference_paper_text is None
    assert req.reference_paper_hashes == []


def test_pyq_extract_endpoint_reads_pdf() -> None:
    pdf_bytes = _make_sample_pdf_bytes(
        "AKTU End Semester Exam 2024\nQ1 (7 Marks): Explain Friend Function and Operator Overloading with C++ code."
    )
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="test-user", email="u@test.com", role="student"
    )
    try:
        client = TestClient(app)
        resp = client.post(
            "/v1/pdfs/pyq-extract",
            files={"files": ("oops_2024_pyq.pdf", pdf_bytes, "application/pdf")},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "Friend Function" in data["extracted_text"]
        assert data["source_filenames"] == ["oops_2024_pyq.pdf"]
        assert len(data["source_hashes"]) == 1
    finally:
        app.dependency_overrides.clear()

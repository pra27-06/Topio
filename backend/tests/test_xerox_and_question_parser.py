"""Tests for Xerox PDF Scanner, Shadow Removal, Split Previews & Sequential Q1..Qn Vision Parser."""

from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace

import fitz
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
import pytest

from app.core.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.services.pdf_ingest.extractor import extract_pdf_bytes, find_sparse_scanned_pages
from app.services.pdf_ingest.question_parser import (
    ParsedExamPaperPayload,
    format_questions_as_text,
    parse_questions_from_xerox_pages,
)
from app.services.pdf_ingest.xerox_enhancer import (
    analyze_pdf_scan_quality,
    enhance_pdf_to_xerox,
    get_xerox_artifact_path,
)


def _make_shadowed_exam_photo_pdf(*, with_broken_hidden_ocr: bool = False) -> bytes:
    """Create a realistic dim yellow-gray photographed exam PDF with text + embedded B-tree box."""
    w, h = 800, 1100
    img = Image.new("RGB", (w, h), (188, 178, 152))  # dim yellow-gray room light
    draw = ImageDraw.Draw(img)
    # Dark corner shadow gradient simulation
    draw.rectangle([0, 0, 120, h], fill=(150, 142, 120))
    # Printed header & questions in dark gray ink
    draw.text((160, 70), "END TERM EXAMINATION - CIC209 DATA STRUCTURES", fill=(45, 45, 45))
    draw.text((80, 160), "Q1 (a) What is DEQUE? How is it different from priority queue?", fill=(40, 40, 40))
    draw.text((80, 220), "Q5 (c) Delete elements 66, 90 from the following B-tree of order 5:", fill=(40, 40, 40))
    # Simple B-tree printed boxes on page
    draw.rectangle([260, 300, 520, 420], outline=(35, 35, 35), width=3)
    draw.rectangle([360, 315, 420, 345], outline=(35, 35, 35), width=2)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    jpg_bytes = buf.getvalue()

    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_image(page.rect, stream=jpg_bytes)
    if with_broken_hidden_ocr:
        # Simulate CamScanner broken hidden OCR characters (>25 chars so legacy check failed!)
        page.insert_text((40, 40), "iii ~~~ ### x a e i o u ?? !!", fontsize=8)
    raw = doc.tobytes()
    doc.close()
    return raw


def _make_clean_digital_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text(
        (50, 72),
        "Chapter 1: Operating Systems.\nProcess scheduling includes FCFS, SJF, and Round Robin algorithms.\n"
        "A process moves between New, Ready, Running, Waiting, and Terminated states during execution.",
        fontsize=12,
    )
    raw = doc.tobytes()
    doc.close()
    return raw


def test_scan_quality_detector_catches_photo_and_garbled_ocr_but_passes_clean_pdf():
    clean_pdf = _make_clean_digital_pdf()
    clean_report = analyze_pdf_scan_quality(clean_pdf)
    assert clean_report.needs_xerox is False

    photo_with_broken_ocr = _make_shadowed_exam_photo_pdf(with_broken_hidden_ocr=True)
    scan_report = analyze_pdf_scan_quality(photo_with_broken_ocr)
    assert scan_report.needs_xerox is True
    assert scan_report.scanned_page_numbers == [1]

    extracted_doc = extract_pdf_bytes(photo_with_broken_ocr, "cic209_scan.pdf", 0, allow_empty=True)
    # Without pdf_bytes, legacy min_chars=25 missed >30 chars of garbage; WITH pdf_bytes it flags page 1!
    sparse_pages = find_sparse_scanned_pages(extracted_doc, pdf_bytes=photo_with_broken_ocr)
    assert sparse_pages == [1]


def test_xerox_enhancer_whitens_background_and_writes_before_after_artifacts():
    raw_pdf = _make_shadowed_exam_photo_pdf(with_broken_hidden_ocr=False)
    res = enhance_pdf_to_xerox(raw_pdf, "cic209.pdf")

    assert res.page_count == 1
    assert res.needs_xerox is True
    assert res.xerox_pdf_path.exists()
    assert len(res.before_preview_paths) == 1 and res.before_preview_paths[0].exists()
    assert len(res.after_preview_paths) == 1 and res.after_preview_paths[0].exists()
    assert len(res.cleaned_page_images) == 1

    # Verify background median pixel of "after" image is bright white (> 240) vs dim raw paper (< 205)
    before_img = Image.open(res.before_preview_paths[0]).convert("L")
    after_img = Image.open(res.after_preview_paths[0]).convert("L")
    assert sum(before_img.get_flattened_data()) / (before_img.width * before_img.height) < 205
    assert sum(after_img.get_flattened_data()) / (after_img.width * after_img.height) > 238

    assert get_xerox_artifact_path(res.xerox_id, "pdf") == res.xerox_pdf_path
    assert get_xerox_artifact_path(res.xerox_id, "before", page=1) == res.before_preview_paths[0]
    assert get_xerox_artifact_path(res.xerox_id, "after", page=1) == res.after_preview_paths[0]


@pytest.mark.asyncio
async def test_question_parser_extracts_sequential_questions_and_crops_diagram(tmp_path: Path):
    raw_pdf = _make_shadowed_exam_photo_pdf(with_broken_hidden_ocr=False)
    xr = enhance_pdf_to_xerox(raw_pdf, "cic209.pdf")

    mock_json = json.dumps(
        {
            "exam_title": "End Term Examination Feb 2023",
            "paper_code": "CIC209",
            "subject_name": "Data Structures",
            "questions": [
                {
                    "question_number": "Q1(a)",
                    "unit": "Compulsory",
                    "marks": 2.5,
                    "question_text": "What is DEQUE? How is it different from priority queue?",
                    "topic_tag": "DEQUE & Priority Queue",
                    "has_diagram": False,
                    "diagram_bbox": None,
                    "diagram_caption": "",
                    "page_number": 1,
                },
                {
                    "question_number": "Q5(c)",
                    "unit": "Unit-II",
                    "marks": 5,
                    "question_text": "Delete elements 66, 90, 87, 56 from the following B-tree of order 5.",
                    "topic_tag": "B-Tree Deletion",
                    "has_diagram": True,
                    "diagram_bbox": [260, 290, 420, 680],
                    "diagram_caption": "Order-5 B-Tree Diagram",
                    "page_number": 1,
                },
            ],
        }
    )

    class _FakeVisionClient:
        async def _call_gemini(self, **kwargs):
            return mock_json

    payload, diagrams, prompt_diags = await parse_questions_from_xerox_pages(
        cleaned_page_images=xr.cleaned_page_images,
        filename="cic209.pdf",
        diagram_output_dir=tmp_path / "diagrams",
        storage_prefix="extracted-diagrams/test123",
        vision_client=_FakeVisionClient(),
    )

    assert isinstance(payload, ParsedExamPaperPayload)
    assert payload.paper_code == "CIC209"
    assert [q.question_number for q in payload.questions] == ["Q1(a)", "Q5(c)"]
    assert payload.questions[1].diagram_id == "xerox_q5_c"
    assert len(diagrams) == 1
    assert (tmp_path / "diagrams" / "xerox_q5_c.png").exists()
    assert prompt_diags[0].id == "xerox_q5_c"

    formatted = format_questions_as_text(payload)
    assert "Q1(a) (2.5M | DEQUE & Priority Queue)" in formatted
    assert "Q5(c) (5M | B-Tree Deletion)" in formatted


def test_xerox_upload_and_artifact_serving_endpoints():
    raw_pdf = _make_shadowed_exam_photo_pdf(with_broken_hidden_ocr=False)
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="test_user", email="student@ipu.ac.in", is_dev_bypass=True
    )
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/v1/pdfs/xerox?parse_questions=false",
                files={"file": ("cic209.pdf", raw_pdf, "application/pdf")},
            )
            assert resp.status_code == 200, resp.text
            data = resp.json()
            assert data["xerox_id"]
            assert data["page_count"] == 1
            assert data["before_preview_url"].endswith("/before?page=1")
            assert data["after_preview_url"].endswith("/after?page=1")

            r_pdf = client.get(data["xerox_pdf_url"])
            assert r_pdf.status_code == 200
            assert r_pdf.content.startswith(b"%PDF")

            r_before = client.get(data["before_preview_url"])
            r_after = client.get(data["after_preview_url"])
            assert r_before.status_code == 200 and r_before.headers["content-type"] == "image/jpeg"
            assert r_after.status_code == 200 and r_after.headers["content-type"] == "image/jpeg"
    finally:
        app.dependency_overrides.pop(get_current_user, None)


@pytest.mark.asyncio
async def test_question_parser_batches_multi_page_pdf_in_parallel(tmp_path: Path):
    dummy_img = b"\xff\xd8\xff\xe0" + b"\x00" * 32
    pages = [(1, dummy_img), (2, dummy_img), (3, dummy_img), (4, dummy_img)]
    call_count = 0

    class _BatchVisionClient:
        async def _call_gemini(self, **kwargs):
            nonlocal call_count
            call_count += 1
            contents_str = " ".join(str(c) for c in kwargs.get("contents", []) if isinstance(c, str))
            if "Page 1" in contents_str:
                return json.dumps(
                    {
                        "exam_title": "End Term",
                        "paper_code": "ES-201",
                        "subject_name": "Computational Methods",
                        "questions": [
                            {
                                "question_number": "Q1(a)",
                                "unit": "Unit-I",
                                "marks": 5,
                                "question_text": "Apply Newton forward interpolation on tabular nodes.",
                                "topic_tag": "Interpolation",
                                "has_diagram": False,
                                "diagram_bbox": None,
                                "diagram_caption": "",
                                "page_number": 1,
                            }
                        ],
                    }
                )
            return json.dumps(
                {
                    "exam_title": "",
                    "paper_code": "",
                    "subject_name": "",
                    "questions": [
                        {
                            "question_number": "Q5(b)",
                            "unit": "General",
                            "marks": 7,
                            "question_text": "Evaluate integral using Simpson 3/8 rule with h=0.25.",
                            "topic_tag": "Numerical Integration",
                            "has_diagram": False,
                            "diagram_bbox": None,
                            "diagram_caption": "",
                            "page_number": 3,
                        }
                    ],
                }
            )

    payload, diagrams, _ = await parse_questions_from_xerox_pages(
        cleaned_page_images=pages,
        filename="es201.pdf",
        diagram_output_dir=tmp_path / "diags",
        storage_prefix="extracted-diagrams/es201",
        vision_client=_BatchVisionClient(),
    )
    assert call_count == 2  # 4 pages -> two 2-page parallel batches
    assert diagrams == []
    assert [q.question_number for q in payload.questions] == ["Q1(a)", "Q5(b)"]
    assert payload.questions[1].unit == "Unit-I"  # Unit carried over cleanly across batches

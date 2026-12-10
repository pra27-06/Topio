"""Tests for parallel Vision OCR on scanned PDFs and backend ingestion disk caching."""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

import fitz
from fastapi.testclient import TestClient

from app.api.v1 import ingest as ingest_api
from app.core.auth import AuthenticatedUser, get_current_user
from app.main import app
from app.services import ncert_service
from app.services.pdf_ingest import diagram_cropper
from app.services.pdf_ingest.extractor import (
    extract_pdf_bytes,
    find_sparse_scanned_pages,
    render_pdf_pages_as_jpeg,
)


def _make_scanned_pdf_bytes(page_count: int, text_pages: dict[int, str] | None = None) -> bytes:
    """Create a realistic PDF whose pages contain rendered raster images (zero selectable text)."""
    doc = fitz.open()
    for page_idx in range(page_count):
        page_num = page_idx + 1
        page = doc.new_page(width=595, height=842)
        if text_pages and page_num in text_pages:
            page.insert_text((48, 80), text_pages[page_num], fontsize=12)
        else:
            # Render an off-screen page with visual lines/text as a raster PNG, then embed only the image
            tmp_doc = fitz.open()
            tmp_page = tmp_doc.new_page(width=400, height=560)
            tmp_page.draw_rect(fitz.Rect(20, 20, 380, 540), color=(0.2, 0.2, 0.2), width=1.5)
            tmp_page.insert_text((36, 60), f"ES-201 Question Paper Page {page_num} [5]", fontsize=14)
            pix = tmp_page.get_pixmap(dpi=72, alpha=False)
            img_bytes = pix.tobytes("jpeg", jpg_quality=75)
            tmp_doc.close()
            page.insert_image(fitz.Rect(20, 20, 575, 822), stream=img_bytes)
    out = doc.tobytes()
    doc.close()
    return out


def test_extractor_allow_empty_and_sparse_helpers() -> None:
    pdf_bytes = _make_scanned_pdf_bytes(3, text_pages={1: "Unit 1 Numerical Methods and Error Analysis"})
    doc = extract_pdf_bytes(pdf_bytes, "mixed_exam.pdf", 0, allow_empty=True)
    assert doc.page_count == 3
    assert find_sparse_scanned_pages(doc) == [2, 3]

    jpegs = render_pdf_pages_as_jpeg(pdf_bytes, [2, 3], dpi=120, quality=75)
    assert [p for p, _ in jpegs] == [2, 3]
    assert all(len(jb) > 500 and jb[:2] == b"\xff\xd8" for _, jb in jpegs)


def test_ingest_12_page_scanned_pdf_batches_ocr_and_caches(tmp_path: Path) -> None:
    # Include a unique marker per test run so SHA-256 doesn't collide across runs
    nonce = uuid.uuid4().hex[:8]
    raw_doc = fitz.open(stream=_make_scanned_pdf_bytes(12), filetype="pdf")
    raw_doc.set_metadata({"title": f"ES-201 Computational Methods {nonce}"})
    pdf_bytes = raw_doc.tobytes()
    raw_doc.close()

    call_batches: list[list[int]] = []

    async def _fake_batch_ocr(*, page_images, source_name, mode_hint="exam_or_notes"):
        pnums = [p[0] for p in page_images]
        call_batches.append(pnums)
        pages = {}
        for pno in pnums:
            if pno == 1:
                pages[pno] = (
                    "Q1(a) Solve $Ax = b$ where $$\\begin{bmatrix} 2 & 1 \\\\ 1 & 3 \\end{bmatrix}$$ [2.5]"
                )
            elif pno == 12:
                pages[pno] = (
                    "Q6(b) Apply Simpson 1/3 rule to:\n| x | 0.0 | 0.5 | 1.0 |\n| --- | --- | --- | --- |\n| y | 1.0 | 1.4 | 2.0 |"
                )
            else:
                pages[pno] = f"Q{pno} Evaluate $\\int_0^1 e^{{-x^2}} dx$ using Newton-Raphson [5]"
        return "ES-201 Computational Methods PYQ", pages

    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="test-user", email="u@test.com", role="student"
    )
    work_dir = tmp_path / "ingest_work"
    try:
        with (
            patch.object(ingest_api, "_INGEST_WORK_ROOT", work_dir),
            patch("app.api.v1.ingest.GeminiLLMClient") as MockClientCls,
        ):
            mock_instance = MockClientCls.return_value
            mock_instance.extract_document_batch_from_images = AsyncMock(side_effect=_fake_batch_ocr)

            client = TestClient(app)
            resp1 = client.post(
                "/v1/pdfs/ingest",
                files={"files": ("ES201_scanned.pdf", pdf_bytes, "application/pdf")},
            )
            assert resp1.status_code == 200, resp1.text
            data1 = resp1.json()
            assert data1["pdf_count"] == 1
            assert len(call_batches) == 4  # 12 pages / 3 pages per batch
            assert sorted(p for batch in call_batches for p in batch) == list(range(1, 13))
            assert "Simpson 1/3 rule" in data1["combined_text_for_prompt"]
            assert "\\begin{bmatrix}" in data1["combined_text_for_prompt"]
            assert data1["diagrams"] == []

            # Second identical upload must hit disk OCR cache without calling Gemini again
            resp2 = client.post(
                "/v1/pdfs/ingest",
                files={"files": ("ES201_scanned.pdf", pdf_bytes, "application/pdf")},
            )
            assert resp2.status_code == 200, resp2.text
            assert len(call_batches) == 4  # unchanged!
            assert "Simpson 1/3 rule" in resp2.json()["combined_text_for_prompt"]
    finally:
        app.dependency_overrides.clear()
        shutil.rmtree(work_dir, ignore_errors=True)


def test_pyq_and_syllabus_extract_read_scanned_multi_page_pdfs(tmp_path: Path) -> None:
    pdf_12 = _make_scanned_pdf_bytes(12)

    async def _fake_batch_ocr(*, page_images, source_name, mode_hint="exam_or_notes"):
        return (
            "Computational Methods PYQ",
            {p[0]: f"Paper Page {p[0]} question content [5]" for p in page_images},
        )

    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="test-user", email="u@test.com", role="student"
    )
    work_dir = tmp_path / "pyq_work"
    try:
        with (
            patch.object(ingest_api, "_INGEST_WORK_ROOT", work_dir),
            patch("app.api.v1.ingest.GeminiLLMClient") as MockClientCls,
        ):
            mock_instance = MockClientCls.return_value
            mock_instance.extract_document_batch_from_images = AsyncMock(side_effect=_fake_batch_ocr)
            client = TestClient(app)

            resp_pyq = client.post(
                "/v1/pdfs/pyq-extract",
                files={"files": ("pyq_scan.pdf", pdf_12, "application/pdf")},
            )
            assert resp_pyq.status_code == 200, resp_pyq.text
            pyq_text = resp_pyq.json()["extracted_text"]
            assert "Paper Page 1 question content" in pyq_text
            assert "Paper Page 12 question content" in pyq_text

            resp_syl = client.post(
                "/v1/pdfs/syllabus-extract",
                files={"files": ("syl_scan.pdf", _make_scanned_pdf_bytes(6), "application/pdf")},
            )
            assert resp_syl.status_code == 200, resp_syl.text
            syl_text = resp_syl.json()["extracted_text"]
            assert "Paper Page 6 question content" in syl_text
    finally:
        app.dependency_overrides.clear()
        shutil.rmtree(work_dir, ignore_errors=True)


def test_diagram_cropper_manifest_cache_avoids_re_rendering(tmp_path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 70), "Figure 1.1 Circuit Diagram", fontsize=12)
    pdf_bytes = doc.tobytes()
    doc.close()

    out_dir = tmp_path / "diags"
    with patch(
        "app.services.pdf_ingest.diagram_cropper.crop_diagrams_from_pdf",
        return_value=[],
    ) as mock_crop:
        diagram_cropper.crop_diagrams_from_pdfs([("a.pdf", pdf_bytes)], out_dir)
        assert mock_crop.call_count == 1
        assert (out_dir / "diagrams_manifest.json").exists()

        # Second call with same output_dir hits manifest cache immediately
        diagram_cropper.crop_diagrams_from_pdfs([("a.pdf", pdf_bytes)], out_dir)
        assert mock_crop.call_count == 1


def test_ncert_ingest_response_disk_cache_hit(tmp_path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 70), "Chapter 1: Chemical Reactions and Equations\nMg + O2 -> MgO", fontsize=12)
    sample_pdf = doc.tobytes()
    doc.close()

    fake_book = {
        "book_code": "iesc1",
        "book_title": "Science",
        "chapter_count": 1,
        "chapters": [{"number": 1, "title": "Matter in Our Surroundings"}],
    }
    cache_dir = tmp_path / "ncert_cache"
    work_dir = tmp_path / "ingest_work"
    with (
        patch.object(ncert_service, "_NCERT_CACHE_DIR", cache_dir),
        patch.object(ncert_service, "_INGEST_WORK_ROOT", work_dir),
        patch("app.services.ncert_service._find_book", return_value=fake_book),
        patch(
            "app.services.ncert_service._validate_and_download_chapters",
            return_value=(fake_book, [1], [sample_pdf]),
        ) as mock_dl,
    ):
        res1 = ncert_service.ingest_ncert_chapters(
            class_level=9,
            subject="Science",
            book_code="iesc1",
            chapter_numbers=[1],
        )
        assert res1.pdf_count == 1
        assert mock_dl.call_count == 1

        # Second call hits full IngestResponse disk cache without touching download/extraction
        res2 = ncert_service.ingest_ncert_chapters(
            class_level=9,
            subject="Science",
            book_code="iesc1",
            chapter_numbers=[1],
        )
        assert res2.combined_hash == res1.combined_hash
        assert mock_dl.call_count == 1

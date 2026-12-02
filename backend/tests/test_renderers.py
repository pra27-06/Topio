from __future__ import annotations

import json
from pathlib import Path

import fitz
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pptx import Presentation

from app.main import app
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import (
    BrandingConfig,
    ClassBand,
    DiagramAsset,
    DiagramSourceType,
    GenerationMode,
    LLMModelName,
    OutputKind,
    OutputLanguage,
)
from app.schemas.envelope import GenerationMeta, TopioRenderPayload
from app.schemas.notes import SchoolNotesDocument
from app.services.renderers.export_service import ExportService
from app.services.renderers.pdf_renderer import render_pdf_and_png
from app.services.renderers.pptx_renderer import render_pptx
from tests.test_llm_clients_and_router import _sample_cheat_sheet_json, _sample_school_notes_json
from tests.test_schemas_and_prompts import _build_valid_40m_cbse_paper, _build_valid_college_notes


def _create_dummy_png(path: Path, color=(37, 99, 235)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (320, 200), color=color)
    img.save(path, format="PNG")
    return path


def _pdf_pages_text(pdf_path: Path) -> list[str]:
    doc = fitz.open(pdf_path)
    try:
        return [doc.load_page(i).get_text("text") for i in range(doc.page_count)]
    finally:
        doc.close()


@pytest.mark.asyncio
async def test_pdf_renderer_school_college_and_branded_cbse(tmp_path: Path):
    diag_png = _create_dummy_png(tmp_path / "diag_0_0.png")
    logo_png = _create_dummy_png(tmp_path / "logo.png", color=(234, 88, 12))
    diag_asset = DiagramAsset(
        diagram_id="diag_0_0",
        source_type=DiagramSourceType.PDF_CROP,
        source_pdf_index=0,
        page_number=1,
        bbox=[0.0, 0.0, 100.0, 100.0],
        storage_path=str(diag_png),
        width_px=320,
        height_px=200,
        ocr_caption="Concave mirror ray diagram",
    )

    # 1. School Notes A4 PDF
    school_doc = SchoolNotesDocument.model_validate_json(_sample_school_notes_json())
    school_payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.SCHOOL_CBSE,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language=OutputLanguage.HINGLISH,
            output_kind=OutputKind.SCHOOL_NOTES,
            model_used=LLMModelName.GPT_4O_MINI,
            title=school_doc.chapter_title,
            source_chapters=["Light"],
        ),
        theme=ClassBand.CLASSES_9_12,
        branding=BrandingConfig(enabled=False),
        diagrams=[diag_asset],
        document=school_doc,
    )
    school_res = await render_pdf_and_png(
        school_payload,
        tmp_path / "school_pdf",
        diagram_file_map={"diag_0_0": diag_png},
    )
    assert school_res.pdf_path.exists()
    school_text = "\n".join(_pdf_pages_text(school_res.pdf_path))
    assert "Light - Reflection and Refraction" in school_text
    assert "diag_0_0" not in school_text  # Raw IDs never printed

    # 2. College Notes A4 PDF (Syllabus Check-Sheet + KaTeX derivations)
    college_doc = CollegeNotesDocument.model_validate(_build_valid_college_notes())
    college_payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.COLLEGE_UG,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="Electrical Engineering",
            language=OutputLanguage.FORMAL_ENGLISH,
            output_kind=OutputKind.COLLEGE_NOTES,
            model_used=LLMModelName.GEMINI_2_5_FLASH,
            title=college_doc.module_metadata.unit_title,
            source_chapters=["RLC"],
        ),
        theme=ClassBand.COLLEGE,
        branding=BrandingConfig(enabled=False),
        diagrams=[diag_asset],
        document=college_doc,
    )
    college_res = await render_pdf_and_png(
        college_payload,
        tmp_path / "college_pdf",
        diagram_file_map={"diag_0_0": diag_png},
    )
    college_text = "\n".join(_pdf_pages_text(college_res.pdf_path))
    assert "Syllabus Check-Sheet" in college_text
    assert "Possible University Exam Questions" in college_text

    # 3. CBSE Paper A4 PDF with Coaching Branding + Separate Answer Key Page Break
    cbse_doc = CbseQuestionPaperDocument.model_validate(_build_valid_40m_cbse_paper())
    cbse_payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.SCHOOL_CBSE,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language=OutputLanguage.FORMAL_ENGLISH,
            output_kind=OutputKind.CBSE_PAPER,
            model_used=LLMModelName.GEMINI_2_5_FLASH,
            title=cbse_doc.paper_metadata.title,
            source_chapters=["Light"],
        ),
        theme=ClassBand.CLASSES_9_12,
        branding=BrandingConfig(
            enabled=True,
            institute_name="Apex Science Academy",
            header_text="Kota Test Series 2026",
            watermark_text="APEX ACADEMY",
            logo_storage_path=str(logo_png),
        ),
        diagrams=[],
        document=cbse_doc,
    )
    cbse_res = await render_pdf_and_png(
        cbse_payload,
        tmp_path / "cbse_pdf",
        logo_file_path=logo_png,
    )
    pages_text = _pdf_pages_text(cbse_res.pdf_path)
    assert len(pages_text) >= 2
    assert "Apex Science Academy" in pages_text[0]
    assert "APEX ACADEMY" in "\n".join(pages_text)
    answer_key_pages = [i for i, t in enumerate(pages_text) if "TEACHER ANSWER KEY" in t]
    assert answer_key_pages and answer_key_pages[0] > 0


@pytest.mark.asyncio
async def test_9_16_cheat_sheet_pdf_and_png(tmp_path: Path):
    sheet_doc = CheatSheetDocument.model_validate_json(_sample_cheat_sheet_json())
    payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.SCHOOL_CBSE,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language=OutputLanguage.FORMAL_ENGLISH,
            output_kind=OutputKind.CHEAT_SHEET,
            model_used=LLMModelName.GPT_4O_MINI,
            title=sheet_doc.title,
            source_chapters=["Light"],
        ),
        theme=ClassBand.CLASSES_9_12,
        branding=BrandingConfig(enabled=False),
        diagrams=[],
        document=sheet_doc,
    )
    res = await render_pdf_and_png(payload, tmp_path / "cheatsheet")
    assert res.pdf_path.exists()
    assert res.png_path is not None and res.png_path.exists()

    with Image.open(res.png_path) as img:
        w, h = img.size
        assert (w, h) == (1080, 1920)  # Exact 9:16 high-DPI PNG (540x960 @ 2x)

    pdf_doc = fitz.open(res.pdf_path)
    try:
        assert pdf_doc.page_count == 1
        rect = pdf_doc.load_page(0).rect
        ratio = rect.width / rect.height
        assert abs(ratio - (9 / 16)) < 0.02
    finally:
        pdf_doc.close()


def test_pptx_renderer_school_and_college_pacing_and_exports_route(tmp_path: Path):
    diag_png = _create_dummy_png(tmp_path / "diag_0_0.png")
    diag_asset = DiagramAsset(
        diagram_id="diag_0_0",
        source_type=DiagramSourceType.PDF_CROP,
        source_pdf_index=0,
        page_number=1,
        bbox=[0.0, 0.0, 100.0, 100.0],
        storage_path=str(diag_png),
        width_px=320,
        height_px=200,
        ocr_caption="Concave mirror ray diagram",
    )

    # School PPTX
    school_doc = SchoolNotesDocument.model_validate_json(_sample_school_notes_json())
    school_payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.SCHOOL_CBSE,
            class_level=8,
            class_band=ClassBand.CLASSES_6_8,
            subject="Science",
            language=OutputLanguage.HINGLISH,
            output_kind=OutputKind.SCHOOL_NOTES,
            model_used=LLMModelName.GPT_4O_MINI,
            title=school_doc.chapter_title,
            source_chapters=["Light"],
        ),
        theme=ClassBand.CLASSES_6_8,
        branding=BrandingConfig(enabled=False),
        diagrams=[diag_asset],
        document=school_doc,
    )
    school_pptx = render_pptx(
        school_payload,
        tmp_path / "school_pptx",
        diagram_file_map={"diag_0_0": diag_png},
    )
    prs_school = Presentation(str(school_pptx))
    # Title (1) + 1 subtopic (1) + 2 summary slides + 1 mixed practice slide = 5 slides
    assert len(prs_school.slides) == 5
    all_school_text = "\n".join(
        shape.text for slide in prs_school.slides for shape in slide.shapes if shape.has_text_frame
    )
    assert "diag_0_0" not in all_school_text
    assert "Mixed Practice Questions" in all_school_text

    # College PPTX (Title + Check-Sheet Table + 3 topic slides + Exam Questions = 6 slides)
    college_doc = CollegeNotesDocument.model_validate(_build_valid_college_notes())
    college_payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.COLLEGE_UG,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="Electrical Engineering",
            language=OutputLanguage.FORMAL_ENGLISH,
            output_kind=OutputKind.COLLEGE_NOTES,
            model_used=LLMModelName.GEMINI_2_5_FLASH,
            title=college_doc.module_metadata.unit_title,
            source_chapters=["RLC"],
        ),
        theme=ClassBand.COLLEGE,
        branding=BrandingConfig(enabled=False),
        diagrams=[diag_asset],
        document=college_doc,
    )
    college_pptx = render_pptx(
        college_payload,
        tmp_path / "college_pptx",
        diagram_file_map={"diag_0_0": diag_png},
    )
    prs_college = Presentation(str(college_pptx))
    assert len(prs_college.slides) == 6
    assert any(shape.has_table for shape in prs_college.slides[1].shapes)


@pytest.mark.asyncio
async def test_export_service_and_download_routes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    sheet_doc = CheatSheetDocument.model_validate_json(_sample_cheat_sheet_json())
    payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.SCHOOL_CBSE,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language=OutputLanguage.FORMAL_ENGLISH,
            output_kind=OutputKind.CHEAT_SHEET,
            model_used=LLMModelName.GPT_4O_MINI,
            title=sheet_doc.title,
            source_chapters=["Light"],
        ),
        theme=ClassBand.CLASSES_9_12,
        branding=BrandingConfig(enabled=True, institute_name="Topio Scholars"),
        diagrams=[],
        document=sheet_doc,
    )

    from app.api.v1 import exports as exports_api

    monkeypatch.setattr(exports_api, "get_export_dir", lambda jid: tmp_path / jid)

    svc = ExportService(supabase_client=None, exports_root=tmp_path)
    artifacts = await svc.render_exports(
        request_hash="deadbeef12345678",
        input_pdf_hashes=["h1"],
        payload=payload,
        was_cache_hit=True,
    )
    assert artifacts.pdf_path is not None and artifacts.pdf_path.exists()
    assert artifacts.png_path is not None and artifacts.png_path.exists()

    client = TestClient(app)
    r_pdf = client.get(f"/v1/exports/{artifacts.job_id}/pdf")
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"] == "application/pdf"

    r_png = client.get(f"/v1/exports/{artifacts.job_id}/png")
    assert r_png.status_code == 200
    assert r_png.headers["content-type"] == "image/png"

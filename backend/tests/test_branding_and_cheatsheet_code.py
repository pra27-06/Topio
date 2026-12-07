from __future__ import annotations

from pathlib import Path

import pytest
from pptx import Presentation

from app.schemas.cheatsheet import (
    CheatCodeSyntaxItem,
    CheatDefinition,
    CheatFormulaCard,
    CheatSheetDocument,
    CheatTopicRevision,
)
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import (
    BrandingConfig,
    ClassBand,
    GenerationMode,
    LLMModelName,
    OutputKind,
    OutputLanguage,
)
from app.schemas.envelope import GenerationMeta, TopioRenderPayload
from app.services.renderers.pdf_renderer import render_pdf_and_png
from app.services.renderers.pptx_renderer import render_pptx
from tests.test_schemas_and_prompts import _build_valid_college_notes


@pytest.mark.asyncio
async def test_topio_logo_watermark_and_cheatsheet_code_syntax(tmp_path: Path) -> None:
    cs_doc = CheatSheetDocument(
        title="OOPS Unit 3 Syntax Sheet",
        subject="OOPS",
        class_band=ClassBand.COLLEGE,
        topic_revisions=[
            CheatTopicRevision(
                topic_name="Classes",
                summary_points=["Encapsulates data and methods", "Instantiated as objects"],
            )
        ],
        code_syntax_blocks=[
            CheatCodeSyntaxItem(
                title="Class Syntax",
                language="C++",
                syntax_snippet="class Box {\npublic:\n  int w;\n};",
                purpose_note="Defines a blueprint with public member w",
            )
        ],
        formula_cards=[
            CheatFormulaCard(name="VTable Lookup", latex=r"vptr \rightarrow vtable", condition_or_unit="O(1)")
        ],
        key_definitions=[
            CheatDefinition(term="Object", concise_definition="Instance of a class."),
            CheatDefinition(term="Encapsulation", concise_definition="Wrapping data and methods together."),
        ],
        high_yield_points=["Use public methods", "Declare virtual destructors", "Avoid raw globals"],
    )
    cs_payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.COLLEGE_UG,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="OOPS",
            language=OutputLanguage.FORMAL_ENGLISH,
            output_kind=OutputKind.CHEAT_SHEET,
            model_used=LLMModelName.GEMINI_3_FLASH_PREVIEW,
            title=cs_doc.title,
            source_chapters=["Unit 3"],
        ),
        theme=ClassBand.COLLEGE,
        branding=BrandingConfig(enabled=False),
        document=cs_doc,
    )
    cs_art = await render_pdf_and_png(cs_payload, tmp_path / "cs")
    cs_html = (tmp_path / "cs" / "render_source.html").read_text(encoding="utf-8")
    assert "data:image/png;base64," in cs_html
    assert "topio-t-watermark" in cs_html
    assert "Essential Code Syntax" in cs_html
    assert "class Box {" in cs_html
    assert cs_art.pdf_path.exists() and cs_art.png_path and cs_art.png_path.exists()

    col_doc = CollegeNotesDocument.model_validate(_build_valid_college_notes())
    col_payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.COLLEGE_UG,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="OOPS",
            language=OutputLanguage.HINGLISH,
            output_kind=OutputKind.COLLEGE_NOTES,
            model_used=LLMModelName.GEMINI_3_FLASH_PREVIEW,
            title=col_doc.module_metadata.unit_title,
            source_chapters=["Unit 3"],
        ),
        theme=ClassBand.COLLEGE,
        branding=BrandingConfig(enabled=False),
        document=col_doc,
    )
    col_art = await render_pdf_and_png(col_payload, tmp_path / "notes")
    notes_html = (tmp_path / "notes" / "render_source.html").read_text(encoding="utf-8")
    assert "@top-left" in notes_html
    assert "topio-t-watermark" in notes_html
    assert "data:image/png;base64," in notes_html
    assert col_art.pdf_path.exists()

    pptx_path = render_pptx(col_payload, tmp_path / "pptx")
    prs = Presentation(str(pptx_path))
    assert len(prs.slides) >= 2
    for slide in prs.slides:
        pics = [sh for sh in slide.shapes if sh.shape_type == 13]  # PICTURE
        assert len(pics) >= 2

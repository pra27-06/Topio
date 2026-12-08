"""Regression tests for literal newline healing, clean section labels, and 1:1 mark-to-item fairness."""

from __future__ import annotations

import fitz
import pytest

from app.core.hashing import compute_request_hash
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.common import BrandingConfig, ClassBand, LLMModelName, OutputKind
from app.schemas.envelope import GenerationMeta, TopioRenderPayload
from app.services.llm.normalizer import normalize_and_validate, normalize_cbse_paper_dict
from app.services.llm.prompts.cbse_and_college import build_cbse_user_prompt, get_paper_blueprint
from app.services.llm.validators import validate_cbse_paper_blueprint
from app.services.renderers.pdf_renderer import _format_rich_text, render_pdf_and_png
from tests.test_schemas_and_prompts import _build_valid_40m_cbse_paper


def test_literal_backslash_n_renders_as_html_breaks_while_preserving_latex():
    rendered = str(_format_rich_text("First line.\\n(i) Point one\\n(ii) Point two\\n\\nIn Rajasthan"))
    assert "\\n" not in rendered
    assert "<br>" in rendered

    # LaTeX commands inside math delimiters must remain intact
    math_rendered = str(_format_rich_text(r"Evaluate $\nabla f + \nu$ cleanly.\nNext line"))
    assert "\\nabla" in math_rendered
    assert "\\nu" in math_rendered
    assert "<br>Next line" in math_rendered


def test_blueprints_and_normalizer_remove_legacy_short_long_question_labels():
    for marks in (30, 40, 80):
        bp = get_paper_blueprint(marks)
        for sec in bp["sections"]:
            title_low = sec["section_title"].lower()
            assert "very short answer" not in title_low
            assert "short answer questions" not in title_low
            assert "long answer questions" not in title_low
        for instr in bp["general_instructions"]:
            assert "very short answer" not in instr.lower()
            assert "short answer (sa)" not in instr.lower()
            assert "long answer (la)" not in instr.lower()

    raw = _build_valid_40m_cbse_paper()
    raw["sections"][1]["section_title"] = "Very Short Answer Questions"
    raw["sections"][2]["section_title"] = "Short Answer Questions"
    raw["sections"][3]["section_title"] = "Long Answer Questions"
    healed = normalize_cbse_paper_dict(raw)
    assert healed["sections"][1]["section_title"] == "2-Mark Concept & Analytical Questions"
    assert healed["sections"][2]["section_title"] == "3-Mark Reasoning & Application Questions"
    assert healed["sections"][3]["section_title"] == "5-Mark Detailed & Multi-Part Questions"


def test_validator_rejects_unfair_3_items_in_1_mark_question():
    raw = _build_valid_40m_cbse_paper()
    # Replicate exact user example: "Name three states having black soil. (1 mark)"
    raw["sections"][1]["questions"][0]["question_text_latex"] = (
        "(a) Name three states having black soil. (1 mark)\\n"
        "(b) Name the crop mainly grown in black soil. (1 mark)"
    )
    doc = normalize_and_validate(
        __import__("json").dumps(raw),
        CbseQuestionPaperDocument,
    )
    errors = validate_cbse_paper_blueprint(doc, expected_total_marks=40)
    assert any("unfair" in err.lower() or "3+ items" in err.lower() for err in errors)

    # Passing version: 1 state for 1 mark OR 3 states for 3 marks
    raw["sections"][1]["questions"][0]["question_text_latex"] = (
        "(a) Name any one state having black soil. (1 mark)\n"
        "(b) Name the crop mainly grown in black soil. (1 mark)"
    )
    fair_doc = normalize_and_validate(
        __import__("json").dumps(raw),
        CbseQuestionPaperDocument,
    )
    assert validate_cbse_paper_blueprint(fair_doc, expected_total_marks=40) == []


@pytest.mark.asyncio
async def test_rendered_cbse_pdf_has_zero_literal_backslash_n_and_no_short_long_headers(tmp_path):
    raw = _build_valid_40m_cbse_paper()
    raw["sections"][0]["questions"][0]["question_text_latex"] = (
        "Which statements describe resource conservation? \\n (i) Planned use. \\n (ii) Zero waste."
    )
    doc = normalize_and_validate(__import__("json").dumps(raw), CbseQuestionPaperDocument)
    payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode="school_cbse",
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Social Science",
            language="Formal English",
            output_kind=OutputKind.CBSE_PAPER,
            model_used=LLMModelName.GEMINI_3_FLASH_PREVIEW,
            title="CBSE Class 10 Geography Practice Paper",
            source_chapters=["Resources and Development"],
        ),
        theme=ClassBand.CLASSES_9_12,
        branding=BrandingConfig(enabled=False),
        document=doc,
    )
    artifacts = await render_pdf_and_png(payload, tmp_path)
    pdf = fitz.open(str(artifacts.pdf_path))
    full_text = "\n".join(page.get_text("text") for page in pdf)
    pdf.close()

    assert "\\n" not in full_text
    assert "Very Short Answer" not in full_text
    assert "Short Answer Questions" not in full_text
    assert "Long Answer Questions" not in full_text


def test_map_chapters_flow_into_cbse_prompt_and_request_hash():
    prompt = build_cbse_user_prompt(
        class_level="Class 10",
        subject="Geography",
        total_marks=40,
        difficulty="Board-Level",
        chapters=[
            {"name": "Water Resources", "content": "Dams and rainwater harvesting"},
            {"name": "Agriculture", "content": "Major crops"},
        ],
        map_chapters=["Water Resources"],
    )
    assert "<map_skill_question_chapters>" in prompt
    assert "Water Resources" in prompt

    h_without = compute_request_hash(
        input_pdf_hashes=["abc"],
        mode="school_cbse",
        class_level=10,
        subject="Geography",
        language="Formal English",
        output_kind="cbse_paper",
        difficulty="Board-Level",
    )
    h_with = compute_request_hash(
        input_pdf_hashes=["abc"],
        mode="school_cbse",
        class_level=10,
        subject="Geography",
        language="Formal English",
        output_kind="cbse_paper",
        difficulty="Board-Level",
        map_chapters=["Water Resources"],
    )
    assert h_without != h_with


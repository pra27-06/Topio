from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from app.core.config import Settings
from app.schemas.common import ClassBand, OutputKind
from app.services.llm.gemini_client import GeminiLLMClient
from app.services.llm.openai_client import OpenAILLMClient
from app.services.llm.prompts.cheat_sheet import CHEATSHEET_9_16_PROMPT
from app.services.llm.prompts.school_notes import SCHOOL_NOTES_PROMPT
from app.services.llm.router import LLMGenerationError, LLMRouter, RouterRequest
from tests.test_schemas_and_prompts import (
    _build_valid_40m_cbse_paper,
    _build_valid_college_notes,
)


def _sample_school_notes_json() -> str:
    return json.dumps(
        {
            "doc_type": "school_notes",
            "class_level": 10,
            "subject": "Science",
            "language": "Hinglish",
            "chapter_title": "Light - Reflection and Refraction",
            "learning_objectives": [
                "Spherical mirrors aur unke ray diagrams samajhna",
                "Mirror formula se numericals solve karna",
            ],
            "topics": [
                {
                    "topic_title": "Spherical Mirrors",
                    "zero_to_hero_intro": "Spoon ke andar aur bahar dekhne par image alag dikhti hai — yahi concave aur convex mirror ka basic concept hai.",
                    "subtopics": [
                        {
                            "subtopic_title": "Concave Mirror Image Formation",
                            "slide_hint_title": "Concave Mirror Rules",
                            "beginner_explanation": "Jab parallel light rays concave mirror se takraati hain, toh woh ek point Focus (F) par milti hain.",
                            "core_concepts": ["Principal Focus", "Centre of Curvature"],
                            "exam_keywords": ["Real and inverted", "Focus", "Aperture"],
                            "callouts": [
                                {
                                    "callout_type": "exam_tip",
                                    "title": "Board Tip",
                                    "body": "Ray diagram mein arrows zaroor draw karein warna 0.5 mark cut sakta hai.",
                                }
                            ],
                            "formulas": [
                                {
                                    "label": "Mirror Formula",
                                    "latex": "\\frac{1}{f} = \\frac{1}{v} + \\frac{1}{u}",
                                    "variables": [
                                        {"symbol_latex": "f", "meaning": "Focal length"}
                                    ],
                                }
                            ],
                            "worked_examples": [],
                            "tables": [],
                            "diagrams": [
                                {
                                    "pdf_diagram_id": "diag_0_0",
                                    "web_search_query": None,
                                    "caption": "Concave mirror ray diagram",
                                }
                            ],
                            "flowcharts": [],
                            "subtopic_questions": [
                                {
                                    "question_text": "Concave mirror mein jab object infinity par ho toh image kahan banti hai?",
                                    "marks": 1,
                                    "answer_text": "Focus (F) par banti hai, real, inverted aur point-sized hoti hai.",
                                }
                            ],
                        }
                    ],
                }
            ],
            "summary_slides": [
                {
                    "slide_title": "Quick Recap 1: Mirror Basics",
                    "bullet_points": ["Concave converging hota hai", "Convex hamesha virtual image deta hai"],
                    "must_remember_formula_latex": "\\frac{1}{f} = \\frac{1}{v} + \\frac{1}{u}",
                },
                {
                    "slide_title": "Quick Recap 2: Sign Convention",
                    "bullet_points": ["Object distance u hamesha negative hota hai", "Concave ka f negative hota hai"],
                    "must_remember_formula_latex": "m = -\\frac{v}{u}",
                },
            ],
            "mixed_practice_questions": [
                {
                    "q_no": 1,
                    "marks": 2,
                    "question_text": "Define principal focus of a concave mirror.",
                    "model_answer": "Point on principal axis where parallel rays converge after reflection.",
                    "marking_points": ["Parallel rays", "Converge at F"],
                },
                {
                    "q_no": 2,
                    "marks": 3,
                    "question_text": "Draw ray diagram for object between C and F.",
                    "model_answer": "Image forms beyond C, real, inverted, enlarged.",
                    "marking_points": ["Ray diagram with arrows", "Nature and position"],
                },
                {
                    "q_no": 3,
                    "marks": 4,
                    "question_text": "Case study on solar concentrators using concave mirrors.",
                    "model_answer": "Parallel sunlight converges at focus producing high heat.",
                    "marking_points": ["Converging property", "Application"],
                },
                {
                    "q_no": 4,
                    "marks": 5,
                    "question_text": "Derive magnification and solve numerical for f = -15 cm, u = -30 cm.",
                    "model_answer": "v = -30 cm, m = -1.",
                    "marking_points": ["Mirror formula", "Correct sign", "Final answer"],
                },
            ],
        }
    )


def _sample_cheat_sheet_json() -> str:
    return json.dumps(
        {
            "doc_type": "cheat_sheet",
            "aspect_ratio": "9:16",
            "language": "Simple English",
            "export_formats": ["pdf", "png"],
            "title": "Light Reflection Cheat Sheet",
            "subject": "Science",
            "class_band": "classes_9_12",
            "formula_cards": [
                {"name": "Mirror Formula", "latex": "\\frac{1}{f}=\\frac{1}{v}+\\frac{1}{u}", "condition_or_unit": "cm or m"}
            ],
            "key_definitions": [
                {"term": "Focal Length", "concise_definition": "Distance between pole and principal focus."},
                {"term": "Magnification", "concise_definition": "Ratio of image height to object height."},
            ],
            "high_yield_points": [
                "Concave mirror has negative focal length.",
                "Convex mirror always gives diminished virtual image.",
                "Plane mirror magnification is +1.",
            ],
            "mini_diagrams": [],
            "quick_comparison_table": None,
            "exam_traps_or_mnemonics": ["Never forget negative sign for u!"],
        }
    )


class _FakeOpenAIClient:
    def __init__(self, payloads: list[str]) -> None:
        self._payloads = list(payloads)
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs):
        self.calls.append(kwargs)
        content = self._payloads.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


class _FakeGeminiClient:
    def __init__(self, payloads: list[str]) -> None:
        self._payloads = list(payloads)
        self.calls: list[dict] = []
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._generate))

    async def _generate(self, **kwargs):
        self.calls.append(kwargs)
        text = self._payloads.pop(0)
        return SimpleNamespace(text=text)


@pytest.mark.asyncio
async def test_openai_client_school_notes_and_cheat_sheet():
    fake_oai = _FakeOpenAIClient([_sample_school_notes_json(), _sample_cheat_sheet_json()])
    client = OpenAILLMClient(client=fake_oai, model="gpt-4o-mini")

    notes = await client.generate_school_notes(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Concave mirror text",
    )
    assert notes.doc_type == "school_notes"
    assert fake_oai.calls[0]["response_format"]["json_schema"]["strict"] is True

    sheet = await client.generate_cheat_sheet(
        class_band=ClassBand.CLASSES_9_12,
        subject="Science",
        source_text="Concave mirror text",
    )
    assert sheet.aspect_ratio == "9:16"
    assert sheet.language == "Simple English"
    assert fake_oai.calls[1]["response_format"]["json_schema"]["strict"] is True


@pytest.mark.asyncio
async def test_gemini_client_cbse_and_college_configs():
    cbse_json = json.dumps(_build_valid_40m_cbse_paper())
    college_json = json.dumps(_build_valid_college_notes())
    fake_gem = _FakeGeminiClient([cbse_json, college_json])
    client = GeminiLLMClient(client=fake_gem, model="gemini-2.5-flash", max_output_tokens=16384)

    paper = await client.generate_cbse_paper(
        class_level="Class 10",
        subject="Science",
        total_marks=40,
        difficulty="Board-Level",
        chapters=[{"name": "Light", "content": "Mirror formula"}],
    )
    assert paper.paper_metadata.total_marks == 40
    cfg_cbse = fake_gem.calls[0]["config"]
    assert cfg_cbse.temperature == 0.35
    assert cfg_cbse.max_output_tokens == 16384

    college = await client.generate_college_notes(
        syllabus_or_chapter_text="RLC circuit",
        language_mode="Formal English",
        subject_name="Electrical Engineering",
    )
    assert college.doc_type == "college_notes"
    cfg_col = fake_gem.calls[1]["config"]
    assert cfg_col.temperature == 0.2
    assert cfg_col.max_output_tokens == 16384


@pytest.mark.asyncio
async def test_cbse_validator_triggers_retry_and_succeeds():
    bad_paper = _build_valid_40m_cbse_paper()
    bad_paper["paper_metadata"]["total_marks"] = 38  # Triggers arithmetic/blueprint validation failure
    good_paper = _build_valid_40m_cbse_paper()

    fake_gem = _FakeGeminiClient([json.dumps(bad_paper), json.dumps(good_paper)])
    gem_client = GeminiLLMClient(client=fake_gem, model="gemini-2.5-flash", max_output_tokens=16384)
    router = LLMRouter(gemini_client=gem_client)

    req = RouterRequest(
        output_kind=OutputKind.CBSE_PAPER,
        class_level=10,
        class_band=ClassBand.CLASSES_9_12,
        subject="Science",
        language="Formal English",
        chapters=[{"name": "Light", "content": "Mirror formula"}],
        combined_text="Mirror formula",
        available_pdf_diagrams=[],
        total_marks=40,
        difficulty="Board-Level",
    )

    doc, model_used = await router.generate(req)
    assert model_used.value == "gemini-2.5-flash"
    assert doc.paper_metadata.total_marks == 40
    assert len(fake_gem.calls) == 2
    assert "<validation_errors_to_fix>" in fake_gem.calls[1]["contents"]


@pytest.mark.asyncio
async def test_router_raises_after_failed_repair_retry():
    bad_paper = _build_valid_40m_cbse_paper()
    bad_paper["paper_metadata"]["total_marks"] = 99
    fake_gem = _FakeGeminiClient([json.dumps(bad_paper), json.dumps(bad_paper)])
    gem_client = GeminiLLMClient(client=fake_gem, model="gemini-2.5-flash", max_output_tokens=16384)
    router = LLMRouter(gemini_client=gem_client)

    req = RouterRequest(
        output_kind=OutputKind.CBSE_PAPER,
        class_level=10,
        class_band=ClassBand.CLASSES_9_12,
        subject="Science",
        language="Formal English",
        chapters=[{"name": "Light", "content": "Mirror formula"}],
        combined_text="Mirror formula",
        available_pdf_diagrams=[],
        total_marks=40,
        difficulty="Board-Level",
    )
    with pytest.raises(LLMGenerationError):
        await router.generate(req)


@pytest.mark.asyncio
async def test_gemini_only_mode_routes_all_four_pipelines_to_gemini():
    fake_gem = _FakeGeminiClient(
        [
            _sample_school_notes_json(),
            _sample_cheat_sheet_json(),
            json.dumps(_build_valid_40m_cbse_paper()),
            json.dumps(_build_valid_college_notes()),
        ]
    )
    gem_client = GeminiLLMClient(client=fake_gem, model="gemini-2.5-flash", max_output_tokens=16384)
    gemini_only_settings = Settings(llm_provider_mode="gemini_only", openai_api_key="")
    router = LLMRouter(gemini_client=gem_client, settings=gemini_only_settings)

    school_doc, school_model = await router.generate(
        RouterRequest(
            output_kind=OutputKind.SCHOOL_NOTES,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language="Hinglish",
            chapters=[{"name": "Light", "content": "Mirror formula"}],
            combined_text="Mirror formula",
            available_pdf_diagrams=[],
        )
    )
    assert school_model.value == "gemini-2.5-flash"
    assert school_doc.doc_type == "school_notes"
    assert fake_gem.calls[0]["config"].system_instruction == SCHOOL_NOTES_PROMPT
    assert fake_gem.calls[0]["config"].response_mime_type == "application/json"

    sheet_doc, sheet_model = await router.generate(
        RouterRequest(
            output_kind=OutputKind.CHEAT_SHEET,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language="Hinglish",
            chapters=[{"name": "Light", "content": "Mirror formula"}],
            combined_text="Mirror formula",
            available_pdf_diagrams=[],
        )
    )
    assert sheet_model.value == "gemini-2.5-flash"
    assert sheet_doc.doc_type == "cheat_sheet"
    assert fake_gem.calls[1]["config"].system_instruction == CHEATSHEET_9_16_PROMPT
    assert fake_gem.calls[1]["config"].response_mime_type == "application/json"

    cbse_doc, cbse_model = await router.generate(
        RouterRequest(
            output_kind=OutputKind.CBSE_PAPER,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language="Formal English",
            chapters=[{"name": "Light", "content": "Mirror formula"}],
            combined_text="Mirror formula",
            available_pdf_diagrams=[],
            total_marks=40,
            difficulty="Board-Level",
        )
    )
    assert cbse_model.value == "gemini-2.5-flash"
    assert cbse_doc.doc_type == "cbse_paper"

    college_doc, college_model = await router.generate(
        RouterRequest(
            output_kind=OutputKind.COLLEGE_NOTES,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="Electrical Engineering",
            language="Formal English",
            chapters=[{"name": "RLC", "content": "RLC transient"}],
            combined_text="RLC transient",
            available_pdf_diagrams=[],
        )
    )
    assert college_model.value == "gemini-2.5-flash"
    assert college_doc.doc_type == "college_notes"


@pytest.mark.asyncio
async def test_hybrid_mode_auto_falls_back_to_gemini_on_openai_429():
    class _FailingQuotaOpenAIClient:
        def __init__(self) -> None:
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

        async def _create(self, **kwargs):
            raise RuntimeError("Error code: 429 - insufficient_quota")

    failing_oai = OpenAILLMClient(client=_FailingQuotaOpenAIClient(), model="gpt-4o-mini")
    fake_gem = _FakeGeminiClient([_sample_school_notes_json(), _sample_cheat_sheet_json()])
    gem_client = GeminiLLMClient(client=fake_gem, model="gemini-2.5-flash", max_output_tokens=16384)

    hybrid_cfg = Settings(llm_provider_mode="hybrid", openai_api_key="sk-proj-validtestkey12345")
    router = LLMRouter(openai_client=failing_oai, gemini_client=gem_client, settings=hybrid_cfg)

    doc_notes, model_notes = await router.generate(
        RouterRequest(
            output_kind=OutputKind.SCHOOL_NOTES,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language="Hinglish",
            chapters=[{"name": "Light", "content": "Mirror formula"}],
            combined_text="Mirror formula",
            available_pdf_diagrams=[],
        )
    )
    assert model_notes.value == "gemini-2.5-flash"
    assert doc_notes.doc_type == "school_notes"

    doc_sheet, model_sheet = await router.generate(
        RouterRequest(
            output_kind=OutputKind.CHEAT_SHEET,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language="Formal English",
            chapters=[{"name": "Light", "content": "Mirror formula"}],
            combined_text="Mirror formula",
            available_pdf_diagrams=[],
        )
    )
    assert model_sheet.value == "gemini-2.5-flash"
    assert doc_sheet.doc_type == "cheat_sheet"

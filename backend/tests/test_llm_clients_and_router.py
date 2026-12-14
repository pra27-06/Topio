from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from google import genai
from google.genai import types
from google.genai._transformers import t_schema

from app.core.config import Settings
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.common import ClassBand, OutputKind
from app.schemas.notes import SchoolNotesDocument
from app.services.llm.gemini_client import GeminiLLMClient, _to_gemini_response_schema
from app.services.llm.openai_client import OpenAILLMClient
from app.services.llm.prompts.cbse_and_college import (
    CBSE_PAPER_RESPONSE_SCHEMA,
    COLLEGE_NOTES_RESPONSE_SCHEMA,
)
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
    def __init__(self, payloads: list[str | Exception]) -> None:
        self._payloads = list(payloads)
        self.calls: list[dict] = []
        self.aio = SimpleNamespace(models=SimpleNamespace(generate_content=self._generate))

    async def _generate(self, **kwargs):
        self.calls.append(kwargs)
        item = self._payloads.pop(0)
        if isinstance(item, Exception):
            raise item
        return SimpleNamespace(text=item)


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
    assert sheet.aspect_ratio == "A4"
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
    assert cfg_cbse.max_output_tokens >= 16384
    assert cfg_cbse.thinking_config.thinking_budget == 512

    college = await client.generate_college_notes(
        syllabus_or_chapter_text="RLC circuit",
        language_mode="Formal English",
        subject_name="Electrical Engineering",
    )
    assert college.doc_type == "college_notes"
    cfg_col = fake_gem.calls[1]["config"]
    assert cfg_col.temperature == 0.2
    assert cfg_col.max_output_tokens >= 16384
    assert cfg_col.thinking_config.thinking_budget == 512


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
    assert model_used.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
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
    assert school_model.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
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
    assert sheet_model.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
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
    assert cbse_model.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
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
    assert college_model.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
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
    assert model_notes.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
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
    assert model_sheet.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
    assert doc_sheet.doc_type == "cheat_sheet"


@pytest.mark.asyncio
async def test_school_notes_normalization_and_repair_retry_for_multi_topic_chapter():
    # Payload 1: Realistic multi-topic Life Processes quirks + missing summary_slides (triggers repair retry)
    quirky_missing_summary = json.dumps(
        {
            "doc_type": "school_notes",
            "class_level": 10,
            "subject": "Science",
            "language": "english",
            "chapter_title": "Life Processes (NCERT Chapter 5)",
            "learning_objectives": ["Understand nutrition", "Understand respiration", "3", "4", "5", "6", "7 extra"],
            "topics": [
                {
                    "topic_title": "Nutrition in Plants and Humans",
                    "zero_to_hero_intro": "Har living organism ko kaam karne ke liye energy chahiye hoti hai.",
                    "subtopics": [
                        {
                            "subtopic_title": "Autotrophic Nutrition & Photosynthesis",
                            "slide_hint_title": "A very long slide hint title exceeding seventy characters that normalizer safely trims",
                            "beginner_explanation": "Green plants sunlight ki help se CO2 aur water ko glucose mein convert karte hain.",
                            "core_concepts": ["Chlorophyll absorbs light", "Stomata control gas exchange"],
                            "exam_keywords": None,
                            "callouts": None,
                            "formulas": None,
                            "worked_examples": None,
                            "tables": [
                                {
                                    "caption": "Photosynthesis Raw Materials",
                                    "headers": ["Input", "Count"],
                                    "rows": [["CO2", 6], ["H2O", 6]],
                                }
                            ],
                            "diagrams": [
                                {
                                    "pdf_diagram_id": "diag_0_1",
                                    "web_search_query": "stomata diagram",
                                    "caption": "Open and closed stomata",
                                }
                            ],
                            "flowcharts": None,
                            "subtopic_questions": [
                                {
                                    "question_text": "Write the balanced chemical equation for photosynthesis.",
                                    "marks": 2,
                                    "answer_text": "6CO2 + 6H2O -> C6H12O6 + 6O2 in sunlight and chlorophyll.",
                                }
                            ],
                        }
                    ],
                },
                {
                    "topic_title": "Respiration and Excretion",
                    "zero_to_hero_intro": "Cellular respiration releases ATP from glucose inside mitochondria.",
                    "subtopics": [
                        {
                            "subtopic_title": "Aerobic vs Anaerobic Respiration",
                            "slide_hint_title": "Respiration Types",
                            "beginner_explanation": "Oxygen ki presence mein complete breakdown hota hai aur 38 ATP milte hain.",
                            "core_concepts": ["Glycolysis in cytoplasm", "Krebs cycle in mitochondria"],
                            "subtopic_questions": [
                                {
                                    "question_text": "Where does pyruvate break down in presence of oxygen?",
                                    "marks": 1,
                                    "answer_text": "Inside the mitochondria.",
                                }
                            ],
                        }
                    ],
                },
            ],
            "summary_slides": [],  # Triggers Pydantic min_length=2 -> exact error passed on repair retry
            "mixed_practice_questions": [
                {
                    "q_no": 1,
                    "marks": 2,
                    "question_text": "Differentiate between autotrophic and heterotrophic nutrition.",
                    "model_answer": "Autotrophs make their own food; heterotrophs depend on others.",
                    "marking_points": ["Own food synthesis", "Dependency"],
                },
                {
                    "q_no": 2,
                    "marks": 3,
                    "question_text": "Explain the three events of photosynthesis.",
                    "model_answer": "Absorption, conversion to chemical energy, reduction of CO2.",
                    "marking_points": ["Light absorption", "Photolysis", "CO2 reduction"],
                },
                {
                    "q_no": 3,
                    "marks": 4,
                    "question_text": "Case study on human digestive enzymes in stomach and small intestine.",
                    "model_answer": "Pepsin digests proteins in acidic medium; trypsin acts in alkaline medium.",
                    "marking_points": ["Pepsin + HCl", "Bile emulsification", "Trypsin"],
                },
                {
                    "q_no": 4,
                    "marks": 5,
                    "question_text": "Describe double circulation in human heart with neat steps.",
                    "model_answer": "Blood passes twice through the heart in one complete cycle.",
                    "marking_points": ["Pulmonary circuit", "Systemic circuit", "Separation of oxygenated blood"],
                },
            ],
        }
    )

    # Payload 2 (Repair Retry): Adds 2 summary_slides while retaining quirky normalizable fields
    repaired_payload = json.loads(quirky_missing_summary)
    repaired_payload["summary_slides"] = [
        {
            "slide_title": "Nutrition & Photosynthesis",
            "bullet_points": ["Autotrophic vs heterotrophic", "Chlorophyll traps sunlight"],
            "must_remember_formula_latex": None,
        },
        {
            "slide_title": "Respiration Pathways",
            "bullet_points": ["Cytoplasm glycolysis", "Mitochondria ATP synthesis"],
            "must_remember_formula_latex": None,
        },
        {
            "slide_title": "Transport & Excretion",
            "bullet_points": ["Double circulation", "Nephron filtration"],
            "must_remember_formula_latex": None,
        },
        {
            "slide_title": "Extra 4th slide trimmed cleanly by normalizer",
            "bullet_points": ["Bullet A", "Bullet B"],
            "must_remember_formula_latex": None,
        },
    ]

    fake_gem = _FakeGeminiClient([quirky_missing_summary, json.dumps(repaired_payload)])
    gem_client = GeminiLLMClient(client=fake_gem, model="gemini-2.5-flash", max_output_tokens=16384)
    router = LLMRouter(
        gemini_client=gem_client,
        settings=Settings(llm_provider_mode="hybrid", openai_api_key=""),
    )

    doc, model_used = await router.generate(
        RouterRequest(
            output_kind=OutputKind.SCHOOL_NOTES,
            class_level=10,
            class_band=ClassBand.CLASSES_9_12,
            subject="Science",
            language="Formal English",
            chapters=[{"name": "Life Processes", "content": "Full 16-page chapter text"}],
            combined_text="Full 16-page chapter text",
            available_pdf_diagrams=[{"id": "diag_0_1", "description": "Stomata"}],
        )
    )

    assert model_used.value in ("gemini-3.1-flash-lite-preview", "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash-lite")
    assert len(doc.topics) == 2
    assert len(doc.summary_slides) == 3  # 4th slide trimmed automatically
    assert len(doc.learning_objectives) == 6  # 7th objective trimmed automatically
    assert doc.topics[0].subtopics[0].tables[0].rows == [["CO2", "6"], ["H2O", "6"]]
    assert doc.topics[0].subtopics[0].diagrams[0].web_search_query is None
    assert len(doc.topics[0].subtopics[0].slide_hint_title) <= 70

    # Verify token budget & exact validation error passed on retry
    assert fake_gem.calls[0]["config"].max_output_tokens >= 16384
    assert "<validation_errors_to_fix>" in fake_gem.calls[1]["contents"]
    assert "summary_slides" in fake_gem.calls[1]["contents"]


def _assert_no_non_string_enums(node) -> None:
    if isinstance(node, list):
        for item in node:
            _assert_no_non_string_enums(item)
    elif isinstance(node, dict):
        if "enum" in node and isinstance(node["enum"], list):
            for val in node["enum"]:
                assert isinstance(val, str), f"Non-string enum entry found: {val!r}"
        for val in node.values():
            _assert_no_non_string_enums(val)


def test_real_google_genai_generate_content_config_for_all_four_pipelines():
    dummy_client = genai.Client(api_key="test-key")
    schemas = {
        "school_notes": _to_gemini_response_schema(SchoolNotesDocument),
        "cheat_sheet": _to_gemini_response_schema(CheatSheetDocument),
        "cbse_paper": CBSE_PAPER_RESPONSE_SCHEMA,
        "college_notes": COLLEGE_NOTES_RESPONSE_SCHEMA,
    }

    for name, schema_dict in schemas.items():
        _assert_no_non_string_enums(schema_dict)
        cfg = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema_dict,
            max_output_tokens=32768,
            thinking_config=types.ThinkingConfig(thinking_budget=1024),
        )
        compiled_schema = t_schema(dummy_client._api_client, cfg.response_schema)
        assert isinstance(compiled_schema, types.Schema), f"{name} failed types.Schema"


@pytest.mark.asyncio
async def test_gemini_stringified_marks_coerce_back_to_int():
    payload = json.loads(_sample_school_notes_json())
    payload["topics"][0]["subtopics"][0]["subtopic_questions"][0]["marks"] = "1"
    for idx, val in enumerate(["2", "3", "4", "5"]):
        payload["mixed_practice_questions"][idx]["marks"] = val

    fake_gem = _FakeGeminiClient([json.dumps(payload)])
    client = GeminiLLMClient(client=fake_gem, model="gemini-2.5-flash")
    doc = await client.generate_school_notes(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Mirror formula",
    )
    assert doc.topics[0].subtopics[0].subtopic_questions[0].marks == 1
    assert [q.marks for q in doc.mixed_practice_questions] == [2, 3, 4, 5]


@pytest.mark.asyncio
async def test_gemini_fallback_skips_503_404_429_and_succeeds():
    fake_gem = _FakeGeminiClient(
        [
            RuntimeError("503 UNAVAILABLE: high demand"),
            RuntimeError("404 NOT_FOUND: no longer available"),
            RuntimeError("429 RESOURCE_EXHAUSTED: rate limit"),
            _sample_school_notes_json(),
        ]
    )
    client = GeminiLLMClient(
        client=fake_gem,
        model="gemini-3.5-flash-lite",
        retry_backoff_seconds=0.0,
    )
    doc = await client.generate_school_notes(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Mirror formula",
    )
    assert doc.doc_type == "school_notes"
    assert [call["model"] for call in fake_gem.calls] == [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-3.8-flash",
        "gemini-4-hydrogen",
    ]
    assert client.last_model_used == "gemini-4-hydrogen"


@pytest.mark.asyncio
async def test_gemini_strips_thinking_config_on_400_and_retries_same_model():
    fake_gem = _FakeGeminiClient(
        [
            RuntimeError("400 INVALID_ARGUMENT: thinking_config is not supported on this model"),
            _sample_school_notes_json(),
        ]
    )
    client = GeminiLLMClient(
        client=fake_gem,
        model="gemini-3.5-flash-lite",
        retry_backoff_seconds=0.0,
    )
    doc = await client.generate_school_notes(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Mirror formula",
    )
    assert doc.doc_type == "school_notes"
    assert len(fake_gem.calls) == 2
    assert fake_gem.calls[0]["model"] == "gemini-3.5-flash-lite"
    assert fake_gem.calls[1]["model"] == "gemini-3.5-flash-lite"
    assert fake_gem.calls[1]["config"].thinking_config is None


def test_generate_endpoint_returns_clean_503_on_upstream_demand_spike():
    from fastapi.testclient import TestClient
    from app.api.v1.generate import get_cache_service, get_llm_router, get_quota_service
    from app.main import app
    from app.services.cache_and_quota.quota_service import QuotaStatus

    class _NoCache:
        def get_by_hash(self, request_hash: str):
            return None

    class _AllowQuota:
        def consume_credit(self, user_id: str, *, is_dev_bypass: bool = False):
            return QuotaStatus(allowed=True, remaining=2, daily_limit=3)

    class _OverloadedRouter:
        async def generate(self, req):
            raise RuntimeError("ServerError: 503 UNAVAILABLE. high demand")

    app.dependency_overrides[get_cache_service] = lambda: _NoCache()
    app.dependency_overrides[get_quota_service] = lambda: _AllowQuota()
    app.dependency_overrides[get_llm_router] = lambda: _OverloadedRouter()
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/v1/generate",
                json={
                    "mode": "school_cbse",
                    "output_kind": "school_notes",
                    "class_level": 10,
                    "subject": "Science",
                    "language": "Hinglish",
                    "input_pdf_hashes": ["hash_life_processes"],
                    "chapters": [{"name": "Life Processes", "content": "Nutrition in plants and animals"}],
                    "ingestion_diagrams": [],
                },
            )
        assert resp.status_code == 503, resp.text
        assert "503" in resp.json()["detail"]
        assert "automatic fallback models" in resp.json()["detail"]
    finally:
        app.dependency_overrides.pop(get_cache_service, None)
        app.dependency_overrides.pop(get_quota_service, None)
        app.dependency_overrides.pop(get_llm_router, None)


@pytest.mark.asyncio
async def test_gemini_400_falls_back_from_schema_to_json_only_and_next_model():
    fake_gem = _FakeGeminiClient(
        [
            RuntimeError("400 INVALID_ARGUMENT: thinking_level not supported"),
            RuntimeError("400 INVALID_ARGUMENT: response_schema constraint has too many states"),
            _sample_school_notes_json(),
        ]
    )
    client = GeminiLLMClient(client=fake_gem, model="gemini-3.1-flash-lite-preview", retry_backoff_seconds=0.0)
    doc = await client.generate_school_notes(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Mirror formula",
    )
    assert doc.doc_type == "school_notes"
    assert len(fake_gem.calls) == 3
    assert fake_gem.calls[1]["config"].thinking_config is None
    assert fake_gem.calls[2]["config"].response_schema is None


@pytest.mark.asyncio
async def test_gemini_discovers_live_models_when_static_models_return_404():
    from types import SimpleNamespace
    import app.services.llm.gemini_client as gc

    gc._DISCOVERED_LIVE_MODELS = []
    gc._DISCOVERED_LIVE_AT = 0.0

    class _DynamicListFakeClient(_FakeGeminiClient):
        def __init__(self, responses):
            super().__init__(responses)
            parent = self

            class _FakeModelsWithList:
                async def generate_content(self, **kwargs):
                    return await parent.aio.models._orig_gen(**kwargs)

                async def list(self):
                    return [
                        SimpleNamespace(name="models/gemini-4-hydrogen-live", supported_actions=["generateContent"]),
                        SimpleNamespace(name="models/text-embedding-004", supported_actions=["embedContent"]),
                    ]

            self.aio.models._orig_gen = self.aio.models.generate_content
            self.aio.models.list = _FakeModelsWithList().list

    fake_gem = _DynamicListFakeClient(
        [
            RuntimeError("404 NOT_FOUND"),
            RuntimeError("404 NOT_FOUND"),
            RuntimeError("404 NOT_FOUND"),
            RuntimeError("404 NOT_FOUND"),
            RuntimeError("404 NOT_FOUND"),
            RuntimeError("404 NOT_FOUND"),
            RuntimeError("404 NOT_FOUND"),
            RuntimeError("404 NOT_FOUND"),
            _sample_school_notes_json(),
        ]
    )
    client = GeminiLLMClient(client=fake_gem, model="gemini-3.1-flash-lite-preview", retry_backoff_seconds=0.0)
    doc = await client.generate_school_notes(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Mirror formula",
    )
    assert doc.doc_type == "school_notes"
    assert client.last_model_used == "gemini-4-hydrogen-live"


@pytest.mark.asyncio
async def test_router_returns_college_notes_gracefully_on_soft_validator_warning():
    soft_college = _build_valid_college_notes()
    # Rename topic to include "Romberg's Algorithm" (math unit, not programming)
    # and strip "Hard" tier on practice_questions to trigger a soft validator warning.
    soft_college["topics"][0]["topic_title"] = "Romberg's Algorithm & Quadrature"
    soft_college["topics"][0]["practice_questions"] = [
        {
            "difficulty": "Easy",
            "question_text": "State Trapezoidal rule formula.",
            "solution_outline": "Integral of f(x) over [a,b] using linear segments.",
        }
    ]
    payload = json.dumps(soft_college)
    topic_payload = json.dumps(soft_college["topics"][0])
    fake_gem = _FakeGeminiClient([payload, topic_payload, payload, topic_payload])
    gem_client = GeminiLLMClient(client=fake_gem, model="gemini-3.5-flash-lite", max_output_tokens=16384)
    router = LLMRouter(gemini_client=gem_client)

    req = RouterRequest(
        output_kind=OutputKind.COLLEGE_NOTES,
        class_level="College",
        class_band=ClassBand.COLLEGE,
        subject="ES-201 Computational Methods",
        language="Hinglish",
        chapters=[{"name": "Unit-2", "content": "Romberg's Algorithm & Simpson's Rule"}],
        combined_text="Romberg's Algorithm & Simpson's Rule",
        available_pdf_diagrams=[],
    )
    doc, _ = await router.generate(req)
    assert doc.doc_type == "college_notes"
    assert fake_gem.calls[0]["config"].max_output_tokens >= 28672

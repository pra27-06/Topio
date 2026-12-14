from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas import (
    CbseQuestionPaperDocument,
    CheatSheetDocument,
    ClassBand,
    CollegeNotesDocument,
    DiagramReference,
    OutputKind,
    SchoolNotesDocument,
    TopioRenderPayload,
)
from app.services.llm.prompts import (
    CBSE_BLUEPRINTS,
    CBSE_PAPER_PROMPT,
    CBSE_PAPER_RESPONSE_SCHEMA,
    CHEAT_SHEET_PROMPT,
    COLLEGE_NOTES_PROMPT,
    COLLEGE_NOTES_RESPONSE_SCHEMA,
    SCHOOL_NOTES_PROMPT,
    build_cbse_user_prompt,
    build_cheat_sheet_user_prompt,
    build_college_user_prompt,
    build_school_notes_user_prompt,
)
from app.services.llm.router import select_model
from app.services.llm.validators import validate_cbse_paper_blueprint


def _build_valid_40m_cbse_paper() -> dict:
    bp = CBSE_BLUEPRINTS["40_marks"]
    sections_out = []
    q_counter = 1

    for sec in bp["sections"]:
        sec_id = sec["section_id"]
        marks_each = sec["marks_per_question"]
        q_count = sec["question_count"]
        internal_choices = sec.get("internal_choices_count", 0)
        questions = []

        for idx in range(q_count):
            has_choice = idx < internal_choices
            if sec_id == "A":
                q_type = "MCQ" if idx < 8 else "ASSERTION_REASON"
                q = {
                    "question_number": q_counter,
                    "question_type": q_type,
                    "marks": 1,
                    "bloom_level": "Understanding",
                    "is_competency_based": idx % 2 == 0,
                    "source_chapter": "Light - Reflection and Refraction",
                    "question_text_latex": f"Sample question {q_counter} with $f = R/2$.",
                    "assertion_text_latex": "Convex mirror always forms virtual image." if q_type == "ASSERTION_REASON" else None,
                    "reason_text_latex": "Its focal length is positive." if q_type == "ASSERTION_REASON" else None,
                    "options": [
                        {"label": "(A)", "text_latex": "Option A"},
                        {"label": "(B)", "text_latex": "Option B"},
                        {"label": "(C)", "text_latex": "Option C"},
                        {"label": "(D)", "text_latex": "Option D"},
                    ],
                    "diagram_description": None,
                    "marking_scheme": {
                        "correct_option": "(A)",
                        "final_answer_latex": "(A) Option A",
                        "steps": [{"step_number": 1, "value_point_latex": "Correct option (A)", "marks_awarded": 1.0}],
                        "common_student_mistake": None,
                    },
                    "has_internal_choice": False,
                    "or_alternative": None,
                    "case_study_sub_questions": None,
                }
            elif sec_id in ("B", "C", "D"):
                q_type = {"B": "VERY_SHORT_ANSWER", "C": "SHORT_ANSWER", "D": "LONG_ANSWER"}[sec_id]
                q = {
                    "question_number": q_counter,
                    "question_type": q_type,
                    "marks": marks_each,
                    "bloom_level": "Applying",
                    "is_competency_based": True,
                    "source_chapter": "Light - Reflection and Refraction",
                    "question_text_latex": f"Solve subjective question {q_counter}.",
                    "assertion_text_latex": None,
                    "reason_text_latex": None,
                    "options": None,
                    "diagram_description": None,
                    "marking_scheme": {
                        "correct_option": None,
                        "final_answer_latex": "Final answer",
                        "steps": [
                            {"step_number": 1, "value_point_latex": "Formula", "marks_awarded": 1.0},
                            {"step_number": 2, "value_point_latex": "Substitution & result", "marks_awarded": float(marks_each - 1)},
                        ],
                        "common_student_mistake": "Sign convention error",
                    },
                    "has_internal_choice": has_choice,
                    "or_alternative": (
                        {
                            "question_text_latex": f"OR alternative for Q{q_counter}.",
                            "diagram_description": None,
                            "marking_scheme": {
                                "final_answer_latex": "OR final answer",
                                "steps": [
                                    {"step_number": 1, "value_point_latex": "Complete derivation", "marks_awarded": float(marks_each)}
                                ],
                            },
                        }
                        if has_choice
                        else None
                    ),
                    "case_study_sub_questions": None,
                }
            else:
                q = {
                    "question_number": q_counter,
                    "question_type": "CASE_STUDY",
                    "marks": 4,
                    "bloom_level": "Analyzing",
                    "is_competency_based": True,
                    "source_chapter": "Light - Reflection and Refraction",
                    "question_text_latex": "A student uses a concave mirror of focal length 15 cm in a school lab.",
                    "assertion_text_latex": None,
                    "reason_text_latex": None,
                    "options": None,
                    "diagram_description": None,
                    "marking_scheme": None,
                    "has_internal_choice": False,
                    "or_alternative": None,
                    "case_study_sub_questions": [
                        {
                            "sub_label": "(i)",
                            "marks": 1,
                            "question_text_latex": "Find radius of curvature.",
                            "marking_scheme": {
                                "final_answer_latex": "$30\\text{ cm}$",
                                "steps": [{"step_number": 1, "value_point_latex": "$R = 2f = 30\\text{ cm}$", "marks_awarded": 1.0}],
                            },
                            "has_internal_choice": False,
                            "or_alternative": None,
                        },
                        {
                            "sub_label": "(ii)",
                            "marks": 1,
                            "question_text_latex": "State nature of image at $u = -30\\text{ cm}$.",
                            "marking_scheme": {
                                "final_answer_latex": "Real and inverted",
                                "steps": [{"step_number": 1, "value_point_latex": "Real, inverted, same size", "marks_awarded": 1.0}],
                            },
                            "has_internal_choice": False,
                            "or_alternative": None,
                        },
                        {
                            "sub_label": "(iii)",
                            "marks": 2,
                            "question_text_latex": "Calculate image distance for $u = -20\\text{ cm}$.",
                            "marking_scheme": {
                                "final_answer_latex": "$v = -60\\text{ cm}$",
                                "steps": [{"step_number": 1, "value_point_latex": "Mirror formula & calculation", "marks_awarded": 2.0}],
                            },
                            "has_internal_choice": True,
                            "or_alternative": {
                                "question_text_latex": "Find magnification when $v = -60\\text{ cm}, u = -20\\text{ cm}$.",
                                "marking_scheme": {
                                    "final_answer_latex": "$m = -3$",
                                    "steps": [{"step_number": 1, "value_point_latex": "$m = -v/u = -3$", "marks_awarded": 2.0}],
                                },
                            },
                        },
                    ],
                }
            questions.append(q)
            q_counter += 1

        sections_out.append(
            {
                "section_id": sec_id,
                "section_title": sec["section_title"],
                "section_instructions": f"Attempt all questions in Section {sec_id}.",
                "section_total_marks": sec["section_total_marks"],
                "questions": questions,
            }
        )

    return {
        "paper_metadata": {
            "title": "CBSE Class 10 Science Practice Paper",
            "class_level": "Class 10",
            "subject": "Science",
            "total_marks": 40,
            "duration_minutes": 90,
            "difficulty": "Board-Level",
            "chapters_covered": ["Light - Reflection and Refraction"],
            "general_instructions": bp["general_instructions"],
        },
        "sections": sections_out,
        "blueprint_verification": {
            "computed_total_marks": 40,
            "total_questions_count": 19,
            "competency_percentage": 50.0,
        },
    }


def _build_valid_college_notes() -> dict:
    return {
        "module_metadata": {
            "unit_title": "Unit 1: Transient Analysis of RLC Circuits",
            "subject_domain": "Electrical Engineering",
            "language_mode": "Formal English",
            "estimated_study_time_minutes": 45,
            "formula_cheat_sheet": [
                {
                    "formula_name": "Series RLC Impedance",
                    "formula_latex": "$$Z = \\sqrt{R^2 + (X_L - X_C)^2}$$",
                    "variables_legend": "$R$: Resistance ($\\Omega$), $X_L, X_C$: Reactances ($\\Omega$)",
                    "when_to_use": "Steady-state AC sinusoidal analysis",
                }
            ],
        },
        "syllabus_check_sheet": [
            {
                "item_id": "CHK-01",
                "topic_name": "RLC Transient Response",
                "subtopic_name": "Natural Response of Series RLC",
                "scope_size": "normal",
                "exam_priority": "High",
                "checked": False,
            }
        ],
        "topics": [
            {
                "topic_id": "TOP-01",
                "topic_title": "Natural Response of Series RLC Circuit",
                "scope_size": "normal",
                "zero_to_hero_intuition": "Think of a car shock absorber: energy bounces between inductor and capacitor while resistor damps it.",
                "textbook_definition": "The natural response is the unforced current/voltage behavior due purely to initial stored energy.",
                "key_terms_glossary": [
                    {"term": "Damping Factor", "simple_meaning": "Rate at which oscillations decay due to resistance."}
                ],
                "detailed_theory_sections": [
                    {
                        "heading": "KVL Formulation",
                        "explanation_latex": "Applying Kirchhoff's Voltage Law around the series loop yields a second-order linear differential equation.",
                        "key_points": ["Inductor opposes sudden current change", "Capacitor opposes sudden voltage change"],
                    },
                    {
                        "heading": "Characteristic Roots & Damping Factor",
                        "explanation_latex": "The characteristic roots $s_{1,2} = -\\alpha \\pm \\sqrt{\\alpha^2 - \\omega_0^2}$ classify underdamped, critically damped, and overdamped behavior.",
                        "key_points": ["Neper frequency $\\alpha = R/(2L)$", "Resonant frequency $\\omega_0 = 1/\\sqrt{LC}$"],
                    },
                    {
                        "heading": "Boundary Conditions & Initial Slopes",
                        "explanation_latex": "Using continuity of inductor current $i(0^+)$ and capacitor voltage $v_C(0^+)$, the integration constants are uniquely determined.",
                        "key_points": ["$i_L(0^+) = i_L(0^-)$", "$v_C(0^+) = v_C(0^-)$"],
                    },
                ],
                "diagram": {
                    "pdf_diagram_id": None,
                    "web_search_query": "series RLC circuit labeled diagram",
                    "caption": "Series RLC circuit with initial switch condition",
                },
                "derivations": [
                    {
                        "derivation_id": "DER-01",
                        "title": "Characteristic Equation of Series RLC",
                        "goal_statement": "Derive the characteristic roots for natural current $i(t)$.",
                        "assumptions_and_boundary_conditions": ["Source-free loop for $t > 0$"],
                        "starting_equation_latex": "$$Ri + L\\frac{di}{dt} + \\frac{1}{C}\\int i\\,dt = 0$$",
                        "steps": [
                            {
                                "step_number": 1,
                                "step_heading": "Differentiate with respect to time",
                                "operation_applied": "Apply d/dt to remove integral",
                                "identity_or_theorem_used": "Fundamental Theorem of Calculus",
                                "explanation": "Differentiating converts the integro-differential equation into a second-order linear ODE.",
                                "equation_latex": "$$L\\frac{d^2i}{dt^2} + R\\frac{di}{dt} + \\frac{1}{C}i = 0$$",
                            }
                        ],
                        "final_result_latex": "$$s^2 + \\frac{R}{L}s + \\frac{1}{LC} = 0$$",
                    }
                ],
                "solved_numericals": [
                    {
                        "problem_id": "NUM-01",
                        "difficulty": "University_Exam",
                        "problem_statement_latex": "Find resonant frequency for $L=1\\text{ H}, C=1\\mu\\text{F}$.",
                        "given_data": [
                            {"symbol_latex": "$L$", "value_with_units": "1 H", "description": "Inductance"}
                        ],
                        "to_find": ["Resonant frequency $\\omega_0$"],
                        "formulas_used_latex": ["$$\\omega_0 = \\frac{1}{\\sqrt{LC}}$$"],
                        "solution_steps": [
                            {
                                "step_number": 1,
                                "step_heading": "Substitute L and C",
                                "explanation": "Plug values in SI units.",
                                "calculation_latex": "$$\\omega_0 = \\frac{1}{\\sqrt{1 \\times 10^{-6}}} = 1000\\text{ rad/s}$$",
                                "intermediate_result": "1000 rad/s",
                            }
                        ],
                        "final_answer_latex": "$$\\omega_0 = 1000\\text{ rad/s}$$",
                        "unit_and_sanity_check": "rad/s matches $1/\\sqrt{\\text{H}\\cdot\\text{F}}$.",
                    }
                ],
                "comparison_tables": [
                    {
                        "table_id": "TBL-01",
                        "table_title": "Damping Regimes",
                        "column_headers": ["Parameter", "Underdamped", "Critically Damped"],
                        "rows": [{"parameter": "Condition", "values": ["$\\alpha < \\omega_0$", "$\\alpha = \\omega_0$"]}],
                        "key_takeaway": "Critical damping settles fastest without overshoot.",
                    }
                ],
                "practice_questions": [
                    {
                        "difficulty": "Basic",
                        "question_text_latex": "Define Neper frequency $\\alpha$ and resonant frequency $\\omega_0$ for a series RLC circuit.",
                        "model_answer_latex": "$\\alpha = R/(2L)$ quantifies exponential decay while $\\omega_0 = 1/\\sqrt{LC}$ sets natural oscillation frequency.",
                        "marking_points": ["State $\\alpha$ formula", "State $\\omega_0$ formula"],
                    },
                    {
                        "difficulty": "Medium",
                        "question_text_latex": "What condition gives critical damping in a series RLC circuit?",
                        "model_answer_latex": "Critical damping occurs when $\\alpha = \\omega_0$, i.e. $R = 2\\sqrt{L/C}$, yielding repeated real roots $s_1 = s_2 = -\\alpha$.",
                        "marking_points": ["Equate $\\alpha = \\omega_0$", "Express $R$ in terms of $L, C$"],
                    },
                    {
                        "difficulty": "Hard",
                        "question_text_latex": "Explain why underdamped oscillations overshoot while overdamped responses decay sluggishly.",
                        "model_answer_latex": "When $\\alpha < \\omega_0$, complex conjugate roots introduce $\\sin(\\omega_d t)$ and $\\cos(\\omega_d t)$ terms causing oscillatory overshoot before settling.",
                        "marking_points": ["Complex conjugate roots", "Damped natural frequency $\\omega_d$"],
                    },
                ],
                "exam_writing_tip": "Draw the RLC circuit and box the three damping conditions to lock in full 7 marks.",
                "ppt_slides": [
                    {
                        "slide_number_in_topic": 1,
                        "slide_title": "Intuition & KVL Setup",
                        "slide_layout": "DIAGRAM_SPLIT",
                        "bullets": ["Energy oscillates between L and C", "Resistor R dissipates energy"],
                        "featured_equation_latex": "$$s^2 + 2\\alpha s + \\omega_0^2 = 0$$",
                        "diagram": {
                            "pdf_diagram_id": "diag_0_0",
                            "web_search_query": None,
                            "caption": "Series RLC loop",
                        },
                        "table_id_ref": None,
                    },
                    {
                        "slide_number_in_topic": 2,
                        "slide_title": "Characteristic Roots & Damping",
                        "slide_layout": "EQUATION_FOCUS",
                        "bullets": ["Alpha = R/(2L)", "Omega_0 = 1/sqrt(LC)"],
                        "featured_equation_latex": "$$s_{1,2} = -\\alpha \\pm \\sqrt{\\alpha^2 - \\omega_0^2}$$",
                        "diagram": None,
                        "table_id_ref": None,
                    },
                    {
                        "slide_number_in_topic": 3,
                        "slide_title": "Damping Cases Comparison",
                        "slide_layout": "TABLE_COMPARISON",
                        "bullets": ["Compare underdamped, critically damped, overdamped"],
                        "featured_equation_latex": None,
                        "diagram": None,
                        "table_id_ref": "TBL-01",
                    },
                ],
            }
        ],
        "possible_university_exam_questions": [
            {
                "question_number": 1,
                "marks": 7,
                "topic_covered": "Natural Response of Series RLC",
                "question_text_latex": "Derive the natural response of a series RLC circuit for all three damping cases.",
                "expected_length_pages": "1.5 - 2 pages",
                "answer_structure_hints": ["Circuit diagram", "KVL + ODE", "3 damping cases with waveforms"],
            }
        ],
    }


def test_all_json_schemas_compile_and_router_matches():
    for model_cls in (
        TopioRenderPayload,
        SchoolNotesDocument,
        CollegeNotesDocument,
        CheatSheetDocument,
        CbseQuestionPaperDocument,
    ):
        schema = model_cls.model_json_schema()
        assert "properties" in schema

    # Default Settings(llm_provider_mode="hybrid", openai_api_key="") falls back to Gemini
    gemini_default_cfg = Settings(llm_provider_mode="hybrid", openai_api_key="")
    for kind in OutputKind:
        assert select_model(kind, gemini_default_cfg).value == "gemini-3.1-flash-lite-preview"

    # Placeholder OpenAI key ("sk-...") also falls back to Gemini
    placeholder_cfg = Settings(llm_provider_mode="hybrid", openai_api_key="sk-...")
    assert select_model(OutputKind.SCHOOL_NOTES, placeholder_cfg).value == "gemini-3.1-flash-lite-preview"
    assert select_model(OutputKind.CHEAT_SHEET, placeholder_cfg).value == "gemini-3.1-flash-lite-preview"

    # Hybrid mode with usable OpenAI key routes school_notes & cheat_sheet to gpt-4o-mini
    hybrid_cfg = Settings(llm_provider_mode="hybrid", openai_api_key="sk-proj-validtestkey12345")
    assert select_model(OutputKind.SCHOOL_NOTES, hybrid_cfg).value == "gpt-4o-mini"
    assert select_model(OutputKind.CHEAT_SHEET, hybrid_cfg).value == "gpt-4o-mini"
    assert select_model(OutputKind.CBSE_PAPER, hybrid_cfg).value == "gemini-3.1-flash-lite-preview"
    assert select_model(OutputKind.COLLEGE_NOTES, hybrid_cfg).value == "gemini-3.1-flash-lite-preview"


def test_cbse_schema_sync_and_blueprint_validator():
    raw_paper = _build_valid_40m_cbse_paper()
    paper = CbseQuestionPaperDocument.model_validate(raw_paper)
    assert paper.doc_type == "cbse_paper"
    errors = validate_cbse_paper_blueprint(paper, expected_total_marks=40)
    assert errors == [], f"Unexpected blueprint errors: {errors}"


def test_college_schema_sync_matches_gemini_schema():
    raw_college = _build_valid_college_notes()
    college = CollegeNotesDocument.model_validate(raw_college)
    assert college.doc_type == "college_notes"
    assert college.topics[0].diagram is not None
    assert college.topics[0].diagram.web_search_query == "series RLC circuit labeled diagram"
    assert set(CBSE_PAPER_RESPONSE_SCHEMA["required"]) == {
        "paper_metadata",
        "sections",
        "blueprint_verification",
    }
    assert set(COLLEGE_NOTES_RESPONSE_SCHEMA["required"]) == {
        "module_metadata",
        "syllabus_check_sheet",
        "topics",
        "possible_university_exam_questions",
    }


def test_diagram_reference_mutual_exclusion():
    with pytest.raises(ValidationError):
        DiagramReference(pdf_diagram_id="diag_0_1", web_search_query="lens", caption="Both set")
    with pytest.raises(ValidationError):
        DiagramReference(pdf_diagram_id=None, web_search_query=None, caption="Neither set")

    valid_web = DiagramReference(pdf_diagram_id=None, web_search_query="ray diagram", caption="Ray diagram")
    assert valid_web.web_search_query == "ray diagram"


def test_all_four_prompt_builders():
    assert "CBSE" in CBSE_PAPER_PROMPT
    assert "B.Tech" in COLLEGE_NOTES_PROMPT
    assert "Hinglish" in SCHOOL_NOTES_PROMPT
    assert "Vertical A4" in CHEAT_SHEET_PROMPT

    p1 = build_cbse_user_prompt(
        class_level="Class 10",
        subject="Science",
        total_marks=40,
        difficulty="Board-Level",
        chapters=[{"name": "Light", "content": "Mirror formula 1/f = 1/v + 1/u"}],
    )
    assert "<blueprint_json>" in p1

    p2 = build_college_user_prompt(
        syllabus_or_chapter_text="RLC Transient Analysis",
        language_mode="Hinglish",
        subject_name="Network Theory",
        available_pdf_diagrams=[{"id": "diag_0_0", "description": "RLC circuit"}],
    )
    assert '<diagram id="diag_0_0">' in p2

    p3 = build_school_notes_user_prompt(
        class_level=10,
        subject="Science",
        language="Hinglish",
        source_text="Refraction of light",
    )
    assert "<language>Hinglish</language>" in p3

    p4 = build_cheat_sheet_user_prompt(
        class_band=ClassBand.CLASSES_9_12,
        subject="Physics",
        source_text="Snell's law",
    )
    assert "<language>Simple English</language>" in p4


def test_custom_marks_blueprints_five_to_hundred():
    from app.services.llm.prompts.cbse_and_college import get_paper_blueprint

    for m in (5, 10, 15, 20, 25, 30, 40, 50, 70, 80, 100):
        bp = get_paper_blueprint(m)
        assert bp["total_marks"] == m
        assert sum(s["section_total_marks"] for s in bp["sections"]) == m
        assert sum(s["question_count"] * s["marks_per_question"] for s in bp["sections"]) == m
        assert all(s["question_count"] >= 1 for s in bp["sections"])

"""Tests for visual graph evaluator/SVG, India/World movable map SVG, normalizers, and PDF rendering."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import (
    BrandingConfig,
    ClassBand,
    GenerationMode,
    InteractiveMapSpec,
    LLMModelName,
    OutputKind,
    OutputLanguage,
    VisualGraphSpec,
)
from app.schemas.envelope import GenerationMeta, TopioRenderPayload
from app.schemas.notes import SchoolNotesDocument
from app.services.llm.normalizer import normalize_and_validate
from app.services.renderers.pdf_renderer import render_pdf_and_png
from app.services.renderers.visual_svg import (
    evaluate_math_expr,
    render_interactive_map_svg,
    render_visual_graph_svg,
)


def test_safe_math_evaluator_expressions() -> None:
    assert evaluate_math_expr("x^3 - 2*x - 5", 2.0) == pytest.approx(-1.0)
    assert evaluate_math_expr("2x + 3(x - 1)", 4.0) == pytest.approx(17.0)
    assert evaluate_math_expr("sin(pi / 2) + exp(0)", 0.0) == pytest.approx(2.0)
    assert evaluate_math_expr("y - x^2 + 1", 2.0, 5.0) == pytest.approx(2.0)
    # Disallowed / malformed expressions return None cleanly without raising
    assert evaluate_math_expr("__import__('os')", 1.0) is None
    assert evaluate_math_expr("1 / x", 0.0) is None


def test_visual_graph_svg_renders_function_shaded_and_bar_modes() -> None:
    func_spec = VisualGraphSpec.model_validate(
        {
            "graph_id": "GR-01",
            "title": "Simpson 1/3 Numerical Integration",
            "subtitle": "f(x) = x^2 + 1 over [0, 2]",
            "graph_kind": "function_plot",
            "x_label": "x",
            "y_label": "f(x)",
            "x_min": -0.5,
            "x_max": 2.5,
            "y_min": 0.0,
            "y_max": 6.0,
            "curves": [
                {
                    "label": "f(x) = x^2 + 1",
                    "expression": "x^2 + 1",
                    "points": [],
                    "color": "cyan",
                    "dashed": False,
                }
            ],
            "highlight_points": [{"x": 2.0, "y": 5.0, "label": "End (2, 5)", "color": "emerald"}],
            "shaded_region": {"curve_index": 0, "a": 0.0, "b": 2.0, "slices": 4, "mode": "simpson"},
            "interactive_tangent_x": 1.0,
            "slope_field_dy_dx": "y - x^2 + 1",
            "plot_style": "line",
            "key_takeaway": "Parabola-fitted strips cut integration error dramatically vs trapezoids.",
        }
    )
    svg = str(render_visual_graph_svg(func_spec))
    assert "<svg" in svg
    assert "<polygon" in svg
    assert "<polyline" in svg
    assert "End (2, 5)" in svg
    assert "Simpson 1/3 Numerical Integration" in svg

    bar_spec = VisualGraphSpec.model_validate(
        {
            "graph_id": "GR-02",
            "title": "Algorithm Runtime Comparison",
            "graph_kind": "data_plot",
            "x_min": 0,
            "x_max": 5,
            "y_min": 0,
            "y_max": 30,
            "curves": [
                {
                    "label": "Operations",
                    "points": [{"x": 1, "y": 2}, {"x": 2, "y": 8}, {"x": 4, "y": 24}],
                    "color": "orange",
                }
            ],
            "plot_style": "bar",
        }
    )
    bar_svg = str(render_visual_graph_svg(bar_spec))
    assert "<rect" in bar_svg


def test_interactive_map_svg_projects_india_and_world() -> None:
    india_map = InteractiveMapSpec.model_validate(
        {
            "map_id": "MAP-01",
            "title": "Nationalism in India: Key Satyagraha & Congress Sites",
            "region": "india",
            "center_lat": 22.5,
            "center_lon": 79.0,
            "initial_zoom": 1.0,
            "markers": [
                {
                    "marker_id": "MK-01",
                    "label": "Dandi",
                    "category": "Salt March",
                    "lat": 20.93,
                    "lon": 72.80,
                    "description": "Endpoint of Gandhi's 240-mile Salt March in April 1930.",
                    "exam_significance": "Frequent Class 10 2-mark map point.",
                },
                {
                    "marker_id": "MK-02",
                    "label": "Champaran",
                    "category": "Satyagraha",
                    "lat": 26.65,
                    "lon": 84.91,
                    "description": "Indigo planters movement in Bihar (1917).",
                    "exam_significance": "First Gandhi Satyagraha in India.",
                },
            ],
            "routes": [
                {
                    "label": "Dandi Salt March",
                    "points": [{"lat": 23.06, "lon": 72.58}, {"lat": 20.93, "lon": 72.80}],
                    "color": "orange",
                }
            ],
            "zones": [
                {
                    "label": "Indo-Gangetic Belt",
                    "points": [
                        {"lat": 25.0, "lon": 77.0},
                        {"lat": 27.0, "lon": 85.0},
                        {"lat": 24.5, "lon": 86.0},
                    ],
                    "color": "emerald",
                }
            ],
            "study_tip": "Mark coastal Gujarat accurately for Dandi.",
        }
    )
    svg = str(render_interactive_map_svg(india_map))
    assert "<svg" in svg
    assert "<polygon" in svg
    assert "<polyline" in svg
    assert "Dandi" in svg
    assert "Champaran" in svg

    world_map = india_map.model_copy(update={"region": "world", "title": "Global Sea Trade"})
    w_svg = str(render_interactive_map_svg(world_map))
    assert "World" in w_svg and "<polygon" in w_svg


def test_normalizer_heals_visual_fields_and_preserves_legacy_docs() -> None:
    sample_college = {
        "doc_type": "college_notes",
        "module_metadata": {
            "unit_title": "Numerical Methods Unit 1",
            "subject_domain": "Computational Methods",
            "language_mode": "Formal English",
            "estimated_study_time_minutes": 45,
            "formula_cheat_sheet": [],
        },
        "syllabus_check_sheet": [
            {
                "item_id": "1.1",
                "topic_name": "Newton-Raphson",
                "subtopic_name": "Tangent Iteration",
                "scope_size": "normal",
                "exam_priority": "High",
                "checked": False,
            }
        ],
        "topics": [
            {
                "topic_id": "TOP-01",
                "topic_title": "Newton-Raphson Method",
                "scope_size": "normal",
                "zero_to_hero_intuition": "Follow tangent slopes to hit the root fast.",
                "textbook_definition": "Iterative open method using first derivative $x_{n+1} = x_n - f(x_n)/f'(x_n)$.",
                "key_terms_glossary": [],
                "detailed_theory_sections": [
                    {
                        "heading": "Algorithm Steps",
                        "explanation_latex": "Step 1: Choose $x_0$. Step 2: Update using $x_{n+1} = x_n - f(x_n)/f'(x_n)$.",
                        "key_points": ["**Convergence:** Quadratic ($O(e_n^2)$) near simple roots."],
                    }
                ],
                "diagram": None,
                "visual_graphs": [
                    {
                        "graph_id": "GR-1",
                        "title": "Root Plot",
                        "graph_kind": "function_plot",
                        "x_min": 0,
                        "x_max": 3,
                        "y_min": -6,
                        "y_max": 10,
                        "curves": [{"label": "f(x)", "expression": "x^3 - 2*x - 5", "color": "blue"}],
                        "interactive_tangent_x": 2.5,
                    }
                ],
                "interactive_maps": [],
                "quick_recall": {
                    "visual_mental_picture": "Slide down the tangent line right onto the x-axis.",
                    "when_to_use": "Use when f'(x) is easy to differentiate and non-zero.",
                    "mistake_to_avoid": "Dividing when f'(x_n) approaches 0 near flat peaks.",
                },
                "derivations": [],
                "solved_numericals": [],
                "code_examples": [],
                "practice_questions": [],
                "comparison_tables": [],
                "exam_writing_tip": "Show 4 iterations to 4 decimal places.",
                "ppt_slides": [
                    {
                        "slide_number_in_topic": 1,
                        "slide_title": "Newton-Raphson",
                        "slide_layout": "EQUATION_FOCUS",
                        "bullets": ["Uses first derivative."],
                        "featured_equation_latex": "$$x_{n+1} = x_n - \\frac{f(x_n)}{f'(x_n)}$$",
                        "diagram": None,
                        "table_id_ref": None,
                    }
                ],
            }
        ],
        "possible_university_exam_questions": [
            {
                "question_number": 1,
                "marks": 7,
                "topic_covered": "Newton-Raphson",
                "question_text_latex": "Find root of $x^3 - 2x - 5 = 0$.",
                "expected_length_pages": "1.5 pages",
                "answer_structure_hints": ["Derive formula and perform 4 iterations."],
            }
        ],
    }

    doc = normalize_and_validate(json.dumps(sample_college), CollegeNotesDocument)
    assert doc.topics[0].visual_graphs[0].curves[0].color == "cyan"  # 'blue' -> 'cyan'
    assert doc.topics[0].quick_recall is not None

    # Also ensure legacy payload WITHOUT visual_graphs/interactive_maps/quick_recall validates cleanly
    legacy = json.loads(json.dumps(sample_college))
    for k in ("visual_graphs", "interactive_maps", "quick_recall"):
        legacy["topics"][0].pop(k, None)
    legacy_doc = normalize_and_validate(json.dumps(legacy), CollegeNotesDocument)
    assert legacy_doc.topics[0].visual_graphs == []
    assert legacy_doc.topics[0].interactive_maps == []
    assert legacy_doc.topics[0].quick_recall is None


@pytest.mark.asyncio
async def test_college_pdf_renders_with_visual_graph_and_map(tmp_path: Path) -> None:
    doc = CollegeNotesDocument.model_validate(
        {
            "doc_type": "college_notes",
            "module_metadata": {
                "unit_title": "ES-201 Visual Notes",
                "subject_domain": "Computational Methods",
                "language_mode": "Formal English",
                "estimated_study_time_minutes": 40,
                "formula_cheat_sheet": [],
            },
            "syllabus_check_sheet": [
                {
                    "item_id": "1.1",
                    "topic_name": "Integration",
                    "subtopic_name": "Simpson 1/3",
                    "scope_size": "normal",
                    "exam_priority": "High",
                    "checked": False,
                }
            ],
            "topics": [
                {
                    "topic_id": "TOP-01",
                    "topic_title": "Simpson 1/3 & Map Context",
                    "scope_size": "normal",
                    "zero_to_hero_intuition": "Fit parabolas over pairs of strips.",
                    "textbook_definition": "Quadrature formula for even sub-intervals $n$.",
                    "key_terms_glossary": [],
                    "detailed_theory_sections": [
                        {
                            "heading": "Core Formula",
                            "explanation_latex": "$$I \\approx \\frac{h}{3}[y_0 + 4y_1 + y_2]$$",
                            "key_points": ["**Condition:** Number of intervals $n$ must be even."],
                        }
                    ],
                    "diagram": None,
                    "visual_graphs": [
                        {
                            "graph_id": "GR-01",
                            "title": "Simpson Curve Strips",
                            "graph_kind": "function_plot",
                            "x_min": 0,
                            "x_max": 2,
                            "y_min": 0,
                            "y_max": 5,
                            "curves": [{"label": "y = x^2 + 1", "expression": "x^2 + 1", "color": "cyan"}],
                            "shaded_region": {"curve_index": 0, "a": 0, "b": 2, "slices": 4, "mode": "simpson"},
                        }
                    ],
                    "interactive_maps": [
                        {
                            "map_id": "MAP-01",
                            "title": "Sample Map",
                            "region": "india",
                            "markers": [
                                {
                                    "marker_id": "MK-01",
                                    "label": "Delhi",
                                    "category": "Center",
                                    "lat": 28.61,
                                    "lon": 77.21,
                                    "description": "GGSIPU region center.",
                                    "exam_significance": "Landmark reference.",
                                }
                            ],
                        }
                    ],
                    "quick_recall": {
                        "visual_mental_picture": "Parabolic cap per 2 sub-intervals.",
                        "when_to_use": "When n is even.",
                        "mistake_to_avoid": "Forgetting n must be even for Simpson 1/3.",
                    },
                    "derivations": [],
                    "solved_numericals": [],
                    "code_examples": [],
                    "practice_questions": [],
                    "comparison_tables": [],
                    "exam_writing_tip": "Verify even n first.",
                    "ppt_slides": [
                        {
                            "slide_number_in_topic": 1,
                            "slide_title": "Simpson 1/3",
                            "slide_layout": "EQUATION_FOCUS",
                            "bullets": ["Even sub-intervals only."],
                            "featured_equation_latex": None,
                            "diagram": None,
                            "table_id_ref": None,
                        }
                    ],
                }
            ],
            "possible_university_exam_questions": [
                {
                    "question_number": 1,
                    "marks": 5,
                    "topic_covered": "Simpson 1/3",
                    "question_text_latex": "State Simpson 1/3 rule.",
                    "expected_length_pages": "1 page",
                    "answer_structure_hints": ["Write formula cleanly."],
                }
            ],
        }
    )

    payload = TopioRenderPayload(
        meta=GenerationMeta(
            mode=GenerationMode.COLLEGE_UG,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="Computational Methods",
            language=OutputLanguage.FORMAL_ENGLISH,
            output_kind=OutputKind.COLLEGE_NOTES,
            model_used=LLMModelName.GEMINI_3_FLASH_PREVIEW,
            title="ES-201 Visual Notes",
            source_chapters=["Unit 1"],
        ),
        theme=ClassBand.COLLEGE,
        branding=BrandingConfig(enabled=False),
        diagrams=[],
        document=doc,
    )
    res = await render_pdf_and_png(payload, tmp_path / "visual_notes")
    assert res.pdf_path.exists()
    assert res.pdf_path.stat().st_size > 15_000

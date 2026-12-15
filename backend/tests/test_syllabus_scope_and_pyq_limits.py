"""Tests for strict syllabus unit boundaries, subtopic completion, PYQ filtering, and 3-PDF/16-page PYQ limits."""

from __future__ import annotations

import copy
import io
import json
from types import SimpleNamespace

import fitz
import pytest
from fastapi.testclient import TestClient

from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings
from app.main import app
from app.schemas.common import ClassBand, OutputKind
from app.services.llm.gemini_client import GeminiLLMClient
from app.services.llm.router import LLMRouter, RouterRequest
from app.services.llm.syllabus_scope import (
    extract_syllabus_subtopics,
    filter_pyq_questions_for_syllabus,
    find_missing_syllabus_subtopics,
)
from tests.test_schemas_and_prompts import _build_valid_college_notes

_USER_UNIT1_SYLLABUS = """Review of Taylor Series, Rolle's Theorem and Mean Value Theorem, Approximations and Errors in numerical computations, Data representation and computer arithmetic, Loss of significance in computation
Location of roots of equation: Bisection method (convergence analysis and implementation), Newton Method (convergence analysis and implementation), Secant Method (convergence analysis and implementation).
Unconstrained one variable function minimization by Fibonacci search, Golden Section Search and Newton's method. Multivariate function minimization by the method of steepest descent, Nelder-Mead Algorithm."""

_SAMPLE_ES201_PYQ = [
    {"question_number": "Q1(a)", "unit": "Compulsory", "marks": 5, "topic_tag": "Newton-Raphson Convergence", "question_text": "Explain the rapid convergence of Newton-Raphson iteration by showing that the convergence is quadratic."},
    {"question_number": "Q1(b)", "unit": "Compulsory", "marks": 5, "topic_tag": "Newton Optimization", "question_text": "Use the Newton methods to Maximize z = -(x1 - sqrt(5))^2 - (x2 - pi)^2 - 10 to within a tolerance of 0.05."},
    {"question_number": "Q1(c)", "unit": "Compulsory", "marks": 5, "topic_tag": "Gaussian Quadrature", "question_text": "Compute the integral I = int_{-2}^{2} e^{-x^2} dx using 3-point Gaussian quadrature."},
    {"question_number": "Q1(d)", "unit": "Compulsory", "marks": 5, "topic_tag": "Lagrange Interpolation", "question_text": "Using sin(0.1)=0.09983 and sin(0.2)=0.19867 find sin(0.15) by Lagrange interpolation."},
    {"question_number": "Q1(e)", "unit": "Compulsory", "marks": 5, "topic_tag": "Gauss Elimination", "question_text": "Solve 3x1 + 2x2 = 18, -x1 + 2x2 = 2 using Gauss elimination method."},
    {"question_number": "Q1(f)", "unit": "Compulsory", "marks": 5, "topic_tag": "Cubic Spline", "question_text": "State whether the following piecewise polynomial is spline or not."},
    {"question_number": "Q1(g)", "unit": "Compulsory", "marks": 5, "topic_tag": "Picard Method ODE", "question_text": "Estimate y(0.20) by Picard's method given dy/dx = x + y + xy, y(0)=1."},
    {"question_number": "Q1(h)", "unit": "Compulsory", "marks": 5, "topic_tag": "Modified Euler ODE", "question_text": "Using Modified Euler's method find y(0.2) given y' = y + e^x, y(0)=0."},
    {"question_number": "Q2(a)", "unit": "UNIT-I", "marks": 6, "topic_tag": "Loss of Significance", "question_text": "Find value of f(x) = 1 - cos(x) at x = 0.1. Modify expression so loss of significant digits can be avoided."},
    {"question_number": "Q2(b)", "unit": "UNIT-I", "marks": 4, "topic_tag": "Lagrange Mean Value Theorem", "question_text": "Explain Lagrange's mean values theorem and verify f(x) = 1/3 x^3 + 2x in [0,3]."},
    {"question_number": "Q3", "unit": "UNIT-I", "marks": 10, "topic_tag": "Nelder-Mead Method", "question_text": "Estimate the minimum value of f(x,y) = x^3 - 4x + y^2 - xy using Nelder-Mead method up to five iterations."},
    {"question_number": "Q4(b)", "unit": "UNIT-II", "marks": 3.5, "topic_tag": "Divided Differences", "question_text": "For f(x) = 1/x^2 find divided differences [a,b] and [a,b,c]."},
    {"question_number": "Q5(b)", "unit": "UNIT-II", "marks": 4, "topic_tag": "Romberg Method", "question_text": "Use Romberg's method to estimate integral 1/(1+x) dx."},
    {"question_number": "Q7(b)", "unit": "UNIT-III", "marks": 6, "topic_tag": "Cholesky Factorization", "question_text": "Determine the Cholesky factorization of symmetric matrix A."},
    {"question_number": "Q8(a)", "unit": "UNIT-IV", "marks": 5, "topic_tag": "Taylor Series ODE", "question_text": "Using Taylor series for y(x), compute y(0.1) where y' = x - y^2, y(0) = 1."},
    {"question_number": "Q9", "unit": "UNIT-IV", "marks": 10, "topic_tag": "Milne Predictor Corrector", "question_text": "Apply Milne's method to solve dy/dx = x - y^2 on 0 <= x <= 1."},
]


def test_extract_syllabus_subtopics_handles_user_unit1_syllabus():
    subs = extract_syllabus_subtopics(_USER_UNIT1_SYLLABUS)
    joined = " | ".join(subs).lower()
    for must_have in (
        "taylor series",
        "rolle",
        "mean value",
        "approximations",
        "data representation",
        "loss of significance",
        "bisection",
        "newton",
        "secant",
        "fibonacci",
        "golden section",
        "steepest descent",
        "nelder-mead",
    ):
        assert must_have in joined, f"Missing parsed subtopic: {must_have} in {subs}"
    assert len(subs) >= 12


def test_filter_pyq_questions_keeps_only_unit1_and_skips_unit2_to_unit4():
    matched, skipped = filter_pyq_questions_for_syllabus(
        _SAMPLE_ES201_PYQ, _USER_UNIT1_SYLLABUS, subject="ES-201 Computational Methods"
    )
    matched_ids = [q["question_number"] for q in matched]
    skipped_ids = [q["question_number"] for q in skipped]

    assert matched_ids == ["Q1(a)", "Q1(b)", "Q2(a)", "Q2(b)", "Q3"]
    for off_id in ("Q1(c)", "Q1(d)", "Q1(e)", "Q1(f)", "Q1(g)", "Q1(h)", "Q4(b)", "Q5(b)", "Q7(b)", "Q8(a)", "Q9"):
        assert off_id in skipped_ids


@pytest.mark.asyncio
async def test_router_strips_off_syllabus_odes_and_generates_missing_bisection_secant_in_parallel():
    base = _build_valid_college_notes()
    newton_only = copy.deepcopy(base["topics"][0])
    newton_only["topic_id"] = "TOP-01"
    newton_only["topic_title"] = "Errors, Taylor Series & Newton-Raphson Method"
    newton_only["detailed_theory_sections"] = [
        {"heading": "Taylor Series & Errors", "explanation_latex": "Taylor series expands functions around a point; loss of significance occurs on close subtraction.", "key_points": ["Truncation vs Round-off", "Avoid $1-\\cos(x)$ subtraction"]},
        {"heading": "Newton-Raphson Iteration", "explanation_latex": "Tangent intersection update $x_{n+1} = x_n - f(x_n)/f'(x_n)$ converges quadratically.", "key_points": ["Order 2 convergence", "Requires $f'(x) \\neq 0$"]},
        {"heading": "Mean Value Theorem", "explanation_latex": "If continuous on $[a,b]$ and differentiable on $(a,b)$, $f'(c) = (f(b)-f(a))/(b-a)$.", "key_points": ["Rolle & LMVT foundation"]},
    ]
    newton_only["code_examples"] = []  # keep non-coding or full topic

    leaked_ode = copy.deepcopy(base["topics"][0])
    leaked_ode["topic_id"] = "TOP-02"
    leaked_ode["topic_title"] = "Ordinary Differential Equations: Milne & RK4"
    leaked_ode["detailed_theory_sections"] = [
        {"heading": "Milne Predictor-Corrector", "explanation_latex": "Multi-step ODE solver using Picard starter values $y_1, y_2, y_3$.", "key_points": ["Unit-IV topic leaked from PYQ"]},
        {"heading": "Runge-Kutta 4th Order", "explanation_latex": "Single step weighted slope average for initial value ODEs.", "key_points": ["Unit-IV ODE"]},
    ]
    leaked_ode["code_examples"] = []

    pass1_doc = {
        "module_metadata": {
            "unit_title": "Unit-1 Roots & Errors",
            "subject_domain": "Engineering Mathematics",
            "language_mode": "Formal English",
            "estimated_study_time_minutes": 90,
            "formula_cheat_sheet": [
                {"formula_name": "Newton-Raphson", "formula_latex": "$$x_{n+1}=x_n-f(x_n)/f'(x_n)$$", "variables_legend": "$x_n$: guess", "when_to_use": "Root finding"},
                {"formula_name": "Runge-Kutta 4th Order", "formula_latex": "$$y_{n+1}=y_n+(k_1+2k_2+2k_3+k_4)/6$$", "variables_legend": "$h$: step", "when_to_use": "ODEs"},
            ],
        },
        "syllabus_check_sheet": [
            {"item_id": "CHK-01", "topic_name": "Root Finding", "subtopic_name": "Newton Method", "scope_size": "normal", "exam_priority": "High", "checked": False},
            {"item_id": "CHK-02", "topic_name": "ODEs", "subtopic_name": "Milne Predictor-Corrector", "scope_size": "normal", "exam_priority": "High", "checked": False},
        ],
        "topics": [newton_only, leaked_ode],
        "possible_university_exam_questions": [
            {"question_number": 1, "marks": 5, "topic_covered": "Newton-Raphson Method", "question_text_latex": "Prove quadratic convergence of Newton-Raphson.", "expected_length_pages": "1.5 pages", "answer_structure_hints": ["Taylor expansion"]},
            {"question_number": 2, "marks": 10, "topic_covered": "Milne ODE Method", "question_text_latex": "Solve dy/dx = x - y^2 by Milne's method.", "expected_length_pages": "2 pages", "answer_structure_hints": ["Picard"]},
        ],
    }

    missing_group_topic = copy.deepcopy(base["topics"][0])
    missing_group_topic["topic_id"] = "TOP-02"
    missing_group_topic["topic_title"] = "Bisection & Secant Methods + Rolle's Theorem"
    missing_group_topic["detailed_theory_sections"] = [
        {"heading": "Bisection Method Convergence & Implementation", "explanation_latex": "Bracketing method halving $[a,b]$ via $c=(a+b)/2$ with linear convergence rate $1/2$.", "key_points": ["Guaranteed convergence when $f(a)f(b)<0$", "Bisection C++ loop"]},
        {"heading": "Secant Method Convergence & Implementation", "explanation_latex": "Replaces derivative with finite slope; superlinear convergence order $p \\approx 1.618$.", "key_points": ["Faster than Bisection", "Two initial guesses"]},
        {"heading": "Rolle's Theorem", "explanation_latex": "When $f(a)=f(b)$ on $[a,b]$, there exists $c \\in (a,b)$ with $f'(c)=0$.", "key_points": ["Horizontal tangent"]},
    ]
    missing_group_topic["code_examples"] = []

    short_unit1_syllabus = (
        "=== WRITTEN SYLLABUS: Unit 1 ===\n"
        "Rolle's Theorem, Mean Value Theorem, Taylor Series, Loss of significance, "
        "Bisection method, Newton Method, Secant Method."
    )

    recorded_prompts: list[str] = []
    responses = [json.dumps(pass1_doc), json.dumps(missing_group_topic)]

    class _FakeGenAI:
        def __init__(self):
            self.calls = 0

        @property
        def aio(self):
            outer = self

            class _Models:
                async def generate_content(self, **kwargs):
                    recorded_prompts.append(str(kwargs.get("contents", "")))
                    txt = responses[min(outer.calls, len(responses) - 1)]
                    outer.calls += 1
                    return SimpleNamespace(text=txt)

            return SimpleNamespace(models=_Models())

    fake_ai = _FakeGenAI()
    gem = GeminiLLMClient(client=fake_ai, model="gemini-3.5-flash-lite")
    router = LLMRouter(gemini_client=gem, settings=Settings(llm_provider_mode="gemini_only"))

    doc, _ = await router.generate(
        RouterRequest(
            output_kind=OutputKind.COLLEGE_NOTES,
            class_level=None,
            class_band=ClassBand.COLLEGE,
            subject="Computational Methods",
            language="Formal English",
            chapters=[{"name": "Unit-1", "content": short_unit1_syllabus}],
            combined_text=short_unit1_syllabus,
            available_pdf_diagrams=[],
            reference_paper_text="Q1(a) Newton-Raphson ... Q9 Milne's method",
            extracted_questions=_SAMPLE_ES201_PYQ,
        )
    )

    # 1. Pass 1 prompt NEVER received off-unit Milne/Romberg/Cholesky PYQs
    assert "Q9" not in recorded_prompts[0]
    assert "Milne" not in recorded_prompts[0]
    assert "Q1(a)" in recorded_prompts[0]
    assert "Q2(b)" in recorded_prompts[0]
    assert "Bisection method" in recorded_prompts[0]

    # 2. Off-syllabus ODEs topic, RK4 formula, Milne check-sheet & Q2 Milne were stripped
    topic_titles = " ".join(t.topic_title for t in doc.topics)
    assert "Milne" not in topic_titles
    assert "Differential Equations" not in topic_titles
    assert all("Runge-Kutta" not in f.formula_name for f in doc.module_metadata.formula_cheat_sheet)
    assert all("Milne" not in q.question_text_latex for q in doc.possible_university_exam_questions)

    # 3. Missing subtopics (Bisection, Secant, Rolle) were generated in parallel & included
    assert fake_ai.calls >= 2
    assert find_missing_syllabus_subtopics(doc, short_unit1_syllabus) == []


def _make_blank_pdf_bytes(num_pages: int) -> bytes:
    doc = fitz.open()
    try:
        for i in range(num_pages):
            page = doc.new_page(width=595, height=842)
            page.insert_text(
                (72, 90),
                f"END TERM EXAMINATION ES-201 Page {i + 1}\nQ{i + 1}(a) Explain Taylor Series and Bisection Method Convergence Analysis.",
            )
        return doc.tobytes()
    finally:
        doc.close()


def test_pyq_extract_allows_3_pdfs_up_to_16_pages_and_rejects_over_16_pages():
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="test_user_pyq", is_dev_bypass=True
    )
    try:
        p5 = _make_blank_pdf_bytes(5)
        p4a = _make_blank_pdf_bytes(4)
        p4b = _make_blank_pdf_bytes(4)
        p6 = _make_blank_pdf_bytes(6)

        with TestClient(app) as client:
            # 3 PDFs totaling 13 pages -> allowed cleanly!
            ok_resp = client.post(
                "/v1/pdfs/pyq-extract",
                files=[
                    ("files", ("pyq1.pdf", io.BytesIO(p5), "application/pdf")),
                    ("files", ("pyq2.pdf", io.BytesIO(p4a), "application/pdf")),
                    ("files", ("pyq3.pdf", io.BytesIO(p4b), "application/pdf")),
                ],
            )
            assert ok_resp.status_code == 200, ok_resp.text
            body = ok_resp.json()
            assert len(body["source_filenames"]) == 3
            assert "Bisection Method" in body["extracted_text"]

            # 3 PDFs totaling 18 pages (>16 limit) -> explicit clear 400 error!
            over_resp = client.post(
                "/v1/pdfs/pyq-extract",
                files=[
                    ("files", ("p1.pdf", io.BytesIO(p6), "application/pdf")),
                    ("files", ("p2.pdf", io.BytesIO(p6), "application/pdf")),
                    ("files", ("p3.pdf", io.BytesIO(p6), "application/pdf")),
                ],
            )
            assert over_resp.status_code == 400
            assert "16 pages" in over_resp.json()["detail"]
    finally:
        app.dependency_overrides.pop(get_current_user, None)

"""Unit tests for C++ sandbox runner, arithmetic verifier, LaTeX/Hinglish sanitizer, SVG labels, and College catalog."""

from __future__ import annotations

import json
import re
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import VisualGraphCurve, VisualGraphPoint, VisualGraphSpec
from app.services.llm.text_sanitizer import (
    sanitize_document_text,
    transliterate_devanagari,
    wrap_bare_latex,
)
from app.services.llm.validators import validate_college_notes
from app.services.renderers.visual_svg import render_visual_graph_svg
from app.services.verification.code_runner import (
    check_cpp_syntax,
    find_gpp_compiler,
    lint_cpp_code,
    sanitize_cpp_code,
    verify_and_fix_arithmetic_in_text,
    verify_and_fix_college_document,
)
from tests.test_schemas_and_prompts import _build_valid_college_notes


def test_sanitize_and_lint_cpp_include_and_float_loop():
    dirty = """#include <iostream> included
#include <cmath>
int main() {
    double x = 0.0, y = 1.0, h = 0.1;
    while (x < 0.5) {
        y += h * (x + y);
        x += h;
    }
    std::cout << y << std::endl;
    return 0;
}"""
    cleaned = sanitize_cpp_code(dirty)
    assert cleaned.splitlines()[0] == "#include <iostream>"
    assert "included" not in cleaned.splitlines()[0]

    lint_errors = lint_cpp_code(cleaned, topic_context="Euler ODE method")
    assert len(lint_errors) == 1
    assert "int n = round" in lint_errors[0]

    clean_loop = cleaned.replace(
        "while (x < 0.5)",
        "int n = 5;\n    for (int i = 0; i < n; i++)",
    ).replace("double x = 0.0, y = 1.0, h = 0.1;", "double x = 0.0, y = 1.0, h = 0.1;")
    assert lint_cpp_code(clean_loop, topic_context="Euler ODE method") == []
    ok, err = check_cpp_syntax(clean_loop)
    assert ok, err


def test_real_gpp_execution_overwrites_hallucinated_rk4_and_heat_outputs():
    raw = _build_valid_college_notes()
    raw["topics"][0]["code_examples"] = [
        {
            "code_id": "CODE-02",
            "title": "RK4 Method for dy/dx = x + y",
            "language": "C++",
            "prerequisite_terms": [],
            "code": """#include <iostream> included
#include <iomanip>
int main() {
    double x = 0.0, y = 1.0, h = 0.1;
    double k1 = h * (x + y);
    double k2 = h * (x + h/2.0 + y + k1/2.0);
    double k3 = h * (x + h/2.0 + y + k2/2.0);
    double k4 = h * (x + h + y + k3);
    y = y + (k1 + 2.0*k2 + 2.0*k3 + k4)/6.0;
    std::cout << std::fixed << std::setprecision(5) << y << std::endl;
    return 0;
}""",
            "line_by_line_explanation": [
                {"line_or_part": "k1..k4", "simple_explanation": "Four RK4 weighted slopes."},
                {"line_or_part": "y + (...)/6", "simple_explanation": "Combines slopes with 1-2-2-1 weighting."},
                {"line_or_part": "setprecision(5)", "simple_explanation": "Prints 5 decimal places."},
                {"line_or_part": "return 0", "simple_explanation": "Exits cleanly."},
            ],
            "dry_run_trace": "Computed slopes k1=0.1, k2=0.11, k3=0.1105, k4=0.12105 -> final y(0.1) = 1.10517",
            "sample_input_output": "Output: y(0.1) = 1.10517",
        }
    ]
    doc = CollegeNotesDocument.model_validate(raw)
    if find_gpp_compiler():
        from app.services.verification.code_runner import execute_cpp_program

        exec_check = execute_cpp_program(
            doc.topics[0].code_examples[0].code,
            sample_input_output=doc.topics[0].code_examples[0].sample_input_output,
        )
        assert exec_check.compiled is True
        if exec_check.executed:
            verify_and_fix_college_document(doc)
        else:
            # Windows Application Control (WinError 4551) blocks unsigned temp .exe execution locally;
            # still test end-to-end overwrite behavior with verified compiler output.
            from app.services.verification import code_runner as cr_mod

            orig_exec = cr_mod.execute_cpp_program
            cr_mod.execute_cpp_program = lambda *a, **kw: cr_mod.CppExecResult(
                compiled=True, executed=True, stdout="1.11034"
            )
            try:
                verify_and_fix_college_document(doc)
            finally:
                cr_mod.execute_cpp_program = orig_exec
        assert "1.11034" in doc.topics[0].code_examples[0].sample_input_output
        assert "1.11034" in doc.topics[0].code_examples[0].dry_run_trace
        assert "1.10517" not in doc.topics[0].code_examples[0].sample_input_output
        assert "#include <iostream>" == doc.topics[0].code_examples[0].code.splitlines()[0]


def test_python_arithmetic_verifier_fixes_num02_typos():
    expr1 = "0.2 + 2 \\times 0.262 + 2 \\times 0.27583 + 0.36555 = 1.64221"
    fixed1, changes1 = verify_and_fix_arithmetic_in_text(expr1)
    assert changes1
    assert "1.64121" in fixed1

    expr2 = "$$y_1 = 1 + \\frac{1}{6}(1.64121) = 1.2737$$"
    fixed2, _ = verify_and_fix_arithmetic_in_text(expr2)
    # rhs segment left side had y_1 = ... = 1.2737: segment after first '=' is pure numeric!
    assert "1.2735" in fixed2


def test_bare_latex_and_hinglish_devanagari_sanitizer():
    messy = "Given: \\alpha = 1.0, \\Delta x = 1.0, y(0.2) \\approx 1.242 and $k_1 = 0.1$."
    wrapped = wrap_bare_latex(messy)
    assert "$\\alpha = 1.0$" in wrapped
    assert "$\\Delta x = 1.0$" in wrapped
    assert "$\\approx 1.242$" in wrapped or "y(0.2) $\\approx 1.242$" in wrapped
    assert "$k_1 = 0.1$" in wrapped
    assert "$$k_1" not in wrapped

    hindi_mixed = "Yeh method boundary values par आधारित hai."
    roman = transliterate_devanagari(hindi_mixed)
    assert not re.search(r"[\u0900-\u097F]", roman)
    assert "aadhaarit" in roman.lower()

    raw = _build_valid_college_notes()
    raw["module_metadata"]["language_mode"] = "Hinglish"
    raw["topics"][0]["zero_to_hero_intuition"] = "Yeh topic Laplace par आधारित hai with \\Delta x = 0.25."
    doc = CollegeNotesDocument.model_validate(raw)
    sanitize_document_text(doc, language_mode="Hinglish")
    assert not re.search(r"[\u0900-\u097F]", doc.topics[0].zero_to_hero_intuition)
    assert "$\\Delta x = 0.25$" in doc.topics[0].zero_to_hero_intuition


def test_validator_flags_missing_elliptic_hyperbolic_pde_and_wrong_milne_starters():
    raw = _build_valid_college_notes()
    raw["topics"][0]["topic_title"] = "Milne Predictor-Corrector & Elliptic Laplace + Hyperbolic Wave PDEs"
    raw["topics"][0]["detailed_theory_sections"][0][
        "explanation_latex"
    ] = "For Milne's method we first compute (y_0, y_1, y_2) using RK4 and solve Laplace."
    doc = CollegeNotesDocument.model_validate(raw)
    errs = validate_college_notes(doc)
    joined = "\n".join(errs).lower()
    assert "milne" in joined
    assert "(y_1, y_2, y_3)" in joined
    assert "laplace" in joined
    assert "wave" in joined


def test_visual_svg_offsets_colliding_labels_and_shows_dashed_legend():
    spec = VisualGraphSpec(
        graph_id="vg_pred_corr",
        title="Euler vs RK4 & Predictor-Corrector",
        x_label="x",
        y_label="y",
        x_min=0,
        x_max=1,
        y_min=0,
        y_max=3,
        curves=[
            VisualGraphCurve(label="Euler (Dashed)", expression="1 + x", color="orange", dashed=True),
            VisualGraphCurve(label="RK4 Exact", expression="exp(x)", color="cyan", dashed=False),
        ],
        highlight_points=[
            VisualGraphPoint(x=0.5, y=1.64, label="Predictor y^(0)", color="orange"),
            VisualGraphPoint(x=0.5, y=1.648, label="Corrector y^(1)", color="emerald"),
        ],
    )
    svg_html = str(render_visual_graph_svg(spec))
    assert "Euler (Dashed)" in svg_html
    assert "border-top:2.5px dashed #f97316" in svg_html
    # Extract Y coordinates of the two highlight point <text> labels and verify they did not collide at identical y!
    ys = re.findall(r'<text[^>]+y="([0-9.]+)"[^>]*>(?:Predictor|Corrector)', svg_html)
    assert len(ys) == 2
    assert abs(float(ys[0]) - float(ys[1])) >= 10.0


def test_college_catalog_endpoint_lists_seven_delhi_universities():
    with TestClient(app) as client:
        resp = client.get("/v1/college/catalog")
    assert resp.status_code == 200
    univs = {u["university_code"]: u for u in resp.json()["universities"]}
    for expected in ("GGSIPU", "DTU", "NSUT", "IGDTUW", "IIITD", "NITD", "IITD"):
        assert expected in univs
    # Verify GGSIPU CSE Sem 3 includes Computational Methods ES-201 & Data Structures CIC-209
    cse = next(b for b in univs["GGSIPU"]["branches"] if b["branch_code"] == "CSE")
    sem3 = next(s for s in cse["semesters"] if s["semester"] == 3)
    codes = {sub["subject_code"] for sub in sem3["subjects"]}
    assert "ES-201" in codes
    assert "CIC-209" in codes


def test_college_notes_synthesizes_missing_ppt_slides_and_cleans_error_dicts():
    import json
    from fastapi import HTTPException
    from app.api.v1.generate import _friendly_generation_error
    from app.schemas.assignment import AssignmentSolutionDocument
    from app.services.llm.normalizer import normalize_and_validate

    # Reproduces the exact failure shown in UI when Gemini omits ppt_slides on Notes generation
    raw_college = json.dumps(
        {
            "module_metadata": {
                "unit_title": "Interpolation & Numerical Integration",
                "subject_domain": "Computational Methods",
                "language_mode": "Formal English",
                "estimated_study_time_minutes": 40,
            },
            "syllabus_check_sheet": [],
            "topics": [
                {
                    "topic_id": "TOP-01",
                    "topic_title": "Lagrange Interpolation",
                    "scope_size": "normal",
                    "zero_to_hero_intuition": "Fits a unique polynomial through unequally spaced nodes.",
                    "textbook_definition": "Lagrange formula constructs basis polynomials L_i(x).",
                    "detailed_theory_sections": [
                        {
                            "heading": "Unequal Spacing Formula",
                            "explanation_latex": "Construct Lagrange basis polynomials $L_i(x)$ for nodes $x_0..x_n$.",
                            "key_points": ["Works on arbitrary spacing", "Exact degree <= n"],
                        },
                        {
                            "heading": "Error Term Bound",
                            "explanation_latex": "Remainder involves $(n+1)$-th derivative and $\\omega(x)$.",
                            "key_points": ["Runge phenomenon near endpoints"],
                        },
                    ],
                    "ppt_slides": [],
                    "practice_questions": [
                        {
                            "difficulty": "Basic",
                            "question_text_latex": "Find Lagrange polynomial for (0,1), (1,3), (3,13).",
                            "model_answer_latex": "Substitute points cleanly to obtain quadratic $P(x)=x^2+x+1$.",
                        },
                        {
                            "difficulty": "Medium",
                            "question_text_latex": "Compare Lagrange vs Newton Divided Difference.",
                            "model_answer_latex": "Divided differences reuse tables when adding nodes; Lagrange recomputes all basis terms.",
                        },
                        {
                            "difficulty": "Hard",
                            "question_text_latex": "Derive the interpolation error bound using Rolle's theorem.",
                            "model_answer_latex": "Construct auxiliary function $g(t)$ with $n+2$ roots and apply Rolle's theorem $n+1$ times.",
                        },
                    ],
                    "exam_writing_tip": "Show each L_i(x) numerator & denominator clearly.",
                }
            ],
            "possible_university_exam_questions": [],
        }
    )

    doc = normalize_and_validate(raw_college, CollegeNotesDocument)
    assert len(doc.topics[0].ppt_slides) >= 1
    assert len(doc.syllabus_check_sheet) >= 1
    assert len(doc.possible_university_exam_questions) >= 1

    # Verify AssignmentSolutionDocument normalizer handles omitted final_answer/steps cleanly
    assign = normalize_and_validate(
        json.dumps(
            {
                "assignment_title": "ES-201 Numerical Integration Sheet",
                "subject": "Computational Methods",
                "questions": [{"question_number": "Q1", "question_text": "Evaluate integral with Simpson 1/3 rule.", "answer_points": ["Result I = 1.366"]}],
            }
        ),
        AssignmentSolutionDocument,
    )
    assert assign.questions[0].final_answer == "Result I = 1.366"

    # Verify HTTPException(dict) never serializes raw Python dict syntax to users
    code, msg = _friendly_generation_error(
        HTTPException(
            status_code=502,
            detail={
                "message": "AI response needed extra cleanup and hit a formatting snag.",
                "validation_errors": ["Schema validation error: ppt_slides"],
            },
        )
    )
    assert code == 502
    assert msg == "AI response needed extra cleanup and hit a formatting snag."
    assert "validation_errors" not in msg
    assert "{" not in msg

    # Verify asyncio.TimeoutError (with empty str) maps to 504 timeout cleanly
    import asyncio
    from app.api.v1.ingest import _clean_extracted_title

    t_code, t_msg = _friendly_generation_error(asyncio.TimeoutError())
    assert t_code == 504
    assert "longer than expected" in t_msg

    # Verify garbled OCR title like 'C-, - ~SfD 2,<:;' is rejected cleanly
    assert _clean_extracted_title("C-, - ~SfD 2,<:;", "Endsem_2023.pdf") == "Endsem 2023"
    assert _clean_extracted_title("ES-201 Computational Methods", "Endsem_2023.pdf") == "ES-201 Computational Methods"

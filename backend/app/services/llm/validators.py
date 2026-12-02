"""Deterministic post-validators for LLM structured outputs."""

from __future__ import annotations

import math

from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.services.llm.prompts.cbse_and_college import CBSE_BLUEPRINTS


def validate_cbse_paper_blueprint(
    paper: CbseQuestionPaperDocument,
    expected_total_marks: int,
) -> list[str]:
    """Verify CBSE paper counts, section totals, internal choices, and step-marks math.

    Returns a list of human-readable error strings; empty list means 100% valid.
    """
    errors: list[str] = []
    blueprint_key = f"{expected_total_marks}_marks"
    if blueprint_key not in CBSE_BLUEPRINTS:
        return [f"Unsupported blueprint marks: {expected_total_marks}"]

    bp = CBSE_BLUEPRINTS[blueprint_key]
    if paper.paper_metadata.total_marks != bp["total_marks"]:
        errors.append(
            f"paper_metadata.total_marks={paper.paper_metadata.total_marks} != {bp['total_marks']}"
        )

    bp_sections = {s["section_id"]: s for s in bp["sections"]}
    paper_sections = {s.section_id: s for s in paper.sections}

    if set(paper_sections.keys()) != set(bp_sections.keys()):
        errors.append(
            f"Section IDs mismatch: got {sorted(paper_sections.keys())}, expected {sorted(bp_sections.keys())}"
        )
        return errors

    computed_total = 0.0
    total_questions = 0

    for sec_id, bp_sec in bp_sections.items():
        sec = paper_sections[sec_id]
        if len(sec.questions) != bp_sec["question_count"]:
            errors.append(
                f"Section {sec_id}: got {len(sec.questions)} questions, expected {bp_sec['question_count']}"
            )

        sec_sum = sum(q.marks for q in sec.questions)
        if not math.isclose(sec_sum, bp_sec["section_total_marks"], abs_tol=1e-6):
            errors.append(
                f"Section {sec_id}: question marks sum to {sec_sum}, expected {bp_sec['section_total_marks']}"
            )

        if sec.section_total_marks != bp_sec["section_total_marks"]:
            errors.append(
                f"Section {sec_id}: section_total_marks={sec.section_total_marks}, expected {bp_sec['section_total_marks']}"
            )

        if "internal_choices_count" in bp_sec:
            choices = sum(1 for q in sec.questions if q.has_internal_choice)
            if choices != bp_sec["internal_choices_count"]:
                errors.append(
                    f"Section {sec_id}: internal choices={choices}, expected {bp_sec['internal_choices_count']}"
                )

        for q in sec.questions:
            total_questions += 1
            computed_total += q.marks

            if q.question_type == "CASE_STUDY":
                if not q.case_study_sub_questions:
                    errors.append(f"Q{q.question_number}: CASE_STUDY missing case_study_sub_questions")
                else:
                    sub_sum = sum(sq.marks for sq in q.case_study_sub_questions)
                    if not math.isclose(sub_sum, q.marks, abs_tol=1e-6):
                        errors.append(
                            f"Q{q.question_number}: case-study sub-question marks sum to {sub_sum} != {q.marks}"
                        )
                    for sq in q.case_study_sub_questions:
                        step_sum = sum(st.marks_awarded for st in sq.marking_scheme.steps)
                        if not math.isclose(step_sum, sq.marks, abs_tol=1e-6):
                            errors.append(
                                f"Q{q.question_number}{sq.sub_label}: marking steps sum to {step_sum} != {sq.marks}"
                            )
                        if sq.has_internal_choice:
                            if not sq.or_alternative:
                                errors.append(
                                    f"Q{q.question_number}{sq.sub_label}: has_internal_choice=True but or_alternative is None"
                                )
                            else:
                                or_sum = sum(
                                    st.marks_awarded for st in sq.or_alternative.marking_scheme.steps
                                )
                                if not math.isclose(or_sum, sq.marks, abs_tol=1e-6):
                                    errors.append(
                                        f"Q{q.question_number}{sq.sub_label} OR: marking steps sum to {or_sum} != {sq.marks}"
                                    )
            else:
                if not q.marking_scheme:
                    errors.append(f"Q{q.question_number}: missing marking_scheme")
                else:
                    step_sum = sum(st.marks_awarded for st in q.marking_scheme.steps)
                    if not math.isclose(step_sum, q.marks, abs_tol=1e-6):
                        errors.append(
                            f"Q{q.question_number}: marking steps sum to {step_sum} != {q.marks}"
                        )
                if q.has_internal_choice:
                    if not q.or_alternative:
                        errors.append(
                            f"Q{q.question_number}: has_internal_choice=True but or_alternative is None"
                        )
                    else:
                        or_sum = sum(
                            st.marks_awarded for st in q.or_alternative.marking_scheme.steps
                        )
                        if not math.isclose(or_sum, q.marks, abs_tol=1e-6):
                            errors.append(
                                f"Q{q.question_number} OR: marking steps sum to {or_sum} != {q.marks}"
                            )

    if not math.isclose(computed_total, bp["total_marks"], abs_tol=1e-6):
        errors.append(f"Paper total marks={computed_total} != {bp['total_marks']}")
    if total_questions != bp["total_questions"]:
        errors.append(f"Total questions={total_questions} != {bp['total_questions']}")

    return errors

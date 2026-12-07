"""Deterministic post-validators for all 4 Topio structured output contracts."""

from __future__ import annotations

import math

from app.schemas.assignment import AssignmentSolutionDocument
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.notes import SchoolNotesDocument
from app.services.llm.prompts.cbse_and_college import get_paper_blueprint


def validate_cbse_paper_blueprint(
    paper: CbseQuestionPaperDocument,
    expected_total_marks: int,
) -> list[str]:
    """Verify CBSE / coaching paper counts, section totals, internal choices, and step-marks math."""
    errors: list[str] = []
    try:
        bp = get_paper_blueprint(expected_total_marks)
    except ValueError as exc:
        return [str(exc)]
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


def validate_school_notes(doc: SchoolNotesDocument) -> list[str]:
    """Verify mandatory sub-topic questions, 2-3 summary slides, and mixed practice marks."""
    errors: list[str] = []
    if not (2 <= len(doc.summary_slides) <= 3):
        errors.append(f"summary_slides must contain 2-3 slides, got {len(doc.summary_slides)}")

    for topic in doc.topics:
        for sub in topic.subtopics:
            if len(sub.subtopic_questions) < 1:
                errors.append(
                    f"Subtopic '{sub.subtopic_title}' must include at least 1 subtopic_question"
                )

    marks_present = {q.marks for q in doc.mixed_practice_questions}
    if len(marks_present) < 2:
        errors.append(
            "mixed_practice_questions must cover multiple mark values across 2, 3, 4, and 5 marks"
        )
    return errors


def validate_college_notes(doc: CollegeNotesDocument) -> list[str]:
    """Verify syllabus check-sheet presence, section depth, code examples, Q&A tiers, and PPT slide pacing."""
    errors: list[str] = []
    if not doc.syllabus_check_sheet:
        errors.append("syllabus_check_sheet must not be empty")

    has_any_code = any(len(t.code_examples) > 0 for t in doc.topics)
    few_topics = len(doc.topics) <= 4

    for topic in doc.topics:
        slide_count = len(topic.ppt_slides)
        if topic.scope_size == "normal" and not (2 <= slide_count <= 4):
            errors.append(
                f"College topic '{topic.topic_title}' has scope_size='normal' (~3 slides), got {slide_count}"
            )
        if topic.scope_size == "small" and not (1 <= slide_count <= 2):
            errors.append(
                f"College topic '{topic.topic_title}' has scope_size='small' (1-2 slides), got {slide_count}"
            )
        if topic.scope_size == "normal" and len(topic.detailed_theory_sections) < 3:
            errors.append(
                f"College topic '{topic.topic_title}' has scope_size='normal' and needs >= 3 detailed_theory_sections covering all subtopics (got {len(topic.detailed_theory_sections)})"
            )
        if has_any_code and few_topics and topic.scope_size == "normal" and len(topic.code_examples) < 2:
            errors.append(
                f"Coding unit topic '{topic.topic_title}' needs >= 2 working code_examples covering its programming subtopics (got {len(topic.code_examples)})"
            )
        diffs = {pq.difficulty for pq in topic.practice_questions}
        missing = {"Basic", "Medium", "Hard"} - diffs
        if missing:
            errors.append(
                f"College topic '{topic.topic_title}' practice_questions must include Basic, Medium, and Hard questions (missing: {', '.join(sorted(missing))})"
            )
    return errors


def validate_cheat_sheet(doc: CheatSheetDocument) -> list[str]:
    errors: list[str] = []
    if doc.language != "Simple English":
        errors.append("CheatSheetDocument.language must be 'Simple English'")
    if doc.aspect_ratio not in ("A4", "9:16"):
        errors.append("CheatSheetDocument.aspect_ratio must be 'A4' or '9:16'")
    return errors


def validate_assignment_solutions(doc: AssignmentSolutionDocument) -> list[str]:
    errors: list[str] = []
    if not doc.questions:
        errors.append("questions must contain at least 1 solved question")
    for q in doc.questions:
        if not q.answer_points:
            errors.append(f"{q.question_number}: answer_points cannot be empty")
        if not q.final_answer.strip():
            errors.append(f"{q.question_number}: final_answer cannot be empty")
    return errors

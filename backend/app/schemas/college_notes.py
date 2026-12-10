from typing import Literal, Optional
from pydantic import Field

from app.schemas.common import (
    DiagramReference,
    InteractiveMapSpec,
    StrictBaseModel,
    TopicQuickRecall,
    VisualGraphSpec,
)


class FormulaCheatItem(StrictBaseModel):
    formula_name: str = Field(..., min_length=1)
    formula_latex: str = Field(..., min_length=1)
    variables_legend: str = Field(..., min_length=1)
    when_to_use: str = Field(..., min_length=1)


class ModuleMetadata(StrictBaseModel):
    unit_title: str = Field(..., min_length=2)
    subject_domain: str = Field(..., min_length=2)
    language_mode: Literal["Formal English", "Hinglish"]
    estimated_study_time_minutes: int = Field(..., gt=0)
    formula_cheat_sheet: list[FormulaCheatItem] = Field(default_factory=list)


class SyllabusCheckItem(StrictBaseModel):
    item_id: str = Field(..., min_length=1)
    topic_name: str = Field(..., min_length=1)
    subtopic_name: str = Field(..., min_length=1)
    scope_size: Literal["normal", "small"]
    exam_priority: Literal["High", "Medium", "Low"]
    checked: bool = False


class KeyTermGlossaryItem(StrictBaseModel):
    term: str = Field(..., min_length=1)
    simple_meaning: str = Field(..., min_length=2)


class DetailedTheorySection(StrictBaseModel):
    heading: str = Field(..., min_length=2)
    explanation_latex: str = Field(..., min_length=5)
    key_points: list[str] = Field(default_factory=list)


class CollegeDerivationStep(StrictBaseModel):
    step_number: int = Field(..., ge=1)
    step_heading: str = Field(..., min_length=1)
    operation_applied: str = Field(..., min_length=1)
    identity_or_theorem_used: Optional[str] = None
    explanation: str = Field(..., min_length=2)
    equation_latex: str = Field(..., min_length=1)


class CollegeDerivation(StrictBaseModel):
    derivation_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=2)
    goal_statement: str = Field(..., min_length=2)
    assumptions_and_boundary_conditions: list[str] = Field(default_factory=list)
    starting_equation_latex: str = Field(..., min_length=1)
    steps: list[CollegeDerivationStep] = Field(..., min_length=1)
    final_result_latex: str = Field(..., min_length=1)


class GivenDataItem(StrictBaseModel):
    symbol_latex: str = Field(..., min_length=1)
    value_with_units: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)


class NumericalSolutionStep(StrictBaseModel):
    step_number: int = Field(..., ge=1)
    step_heading: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=2)
    calculation_latex: str = Field(..., min_length=1)
    intermediate_result: str = Field(..., min_length=1)


class SolvedNumerical(StrictBaseModel):
    problem_id: str = Field(..., min_length=1)
    difficulty: Literal["Foundational", "University_Exam", "GATE_Standard"]
    problem_statement_latex: str = Field(..., min_length=3)
    given_data: list[GivenDataItem] = Field(default_factory=list)
    to_find: list[str] = Field(..., min_length=1)
    formulas_used_latex: list[str] = Field(default_factory=list)
    solution_steps: list[NumericalSolutionStep] = Field(..., min_length=1)
    final_answer_latex: str = Field(..., min_length=1)
    unit_and_sanity_check: str = Field(..., min_length=2)


class ComparisonTableRow(StrictBaseModel):
    parameter: str = Field(..., min_length=1)
    values: list[str] = Field(..., min_length=1)


class ComparisonTable(StrictBaseModel):
    table_id: str = Field(..., min_length=1)
    table_title: str = Field(..., min_length=2)
    column_headers: list[str] = Field(..., min_length=2)
    rows: list[ComparisonTableRow] = Field(..., min_length=1)
    key_takeaway: str = Field(..., min_length=2)


class CodeLineExplanation(StrictBaseModel):
    line_or_part: str = Field(..., min_length=1)
    simple_explanation: str = Field(..., min_length=2)


class CollegeCodeExample(StrictBaseModel):
    code_id: str = Field(..., min_length=1)
    title: str = Field(..., min_length=2)
    language: str = Field(..., min_length=1)
    prerequisite_terms: list[KeyTermGlossaryItem] = Field(default_factory=list)
    code: str = Field(..., min_length=5)
    line_by_line_explanation: list[CodeLineExplanation] = Field(..., min_length=1)
    dry_run_trace: str = Field(..., min_length=3)
    sample_input_output: str = Field(..., min_length=2)


class CollegeTopicPracticeQA(StrictBaseModel):
    difficulty: Literal["Basic", "Medium", "Hard"]
    question_text_latex: str = Field(..., min_length=5)
    model_answer_latex: str = Field(..., min_length=5)
    marking_points: list[str] = Field(default_factory=list)


class CollegePptSlide(StrictBaseModel):
    slide_number_in_topic: int = Field(..., ge=1)
    slide_title: str = Field(..., min_length=2)
    slide_layout: Literal[
        "CONCEPT_BULLETS",
        "EQUATION_FOCUS",
        "DIAGRAM_SPLIT",
        "TABLE_COMPARISON",
        "NUMERICAL_SUMMARY",
    ]
    bullets: list[str] = Field(default_factory=list)
    featured_equation_latex: Optional[str] = None
    diagram: Optional[DiagramReference] = None
    table_id_ref: Optional[str] = None


class CollegeTopic(StrictBaseModel):
    topic_id: str = Field(..., min_length=1)
    topic_title: str = Field(..., min_length=2)
    scope_size: Literal["normal", "small"]
    zero_to_hero_intuition: str = Field(..., min_length=5)
    textbook_definition: str = Field(..., min_length=5)
    key_terms_glossary: list[KeyTermGlossaryItem] = Field(default_factory=list)
    detailed_theory_sections: list[DetailedTheorySection] = Field(..., min_length=1)
    diagram: Optional[DiagramReference] = None
    visual_graphs: list[VisualGraphSpec] = Field(default_factory=list)
    interactive_maps: list[InteractiveMapSpec] = Field(default_factory=list)
    quick_recall: Optional[TopicQuickRecall] = None
    derivations: list[CollegeDerivation] = Field(default_factory=list)
    solved_numericals: list[SolvedNumerical] = Field(default_factory=list)
    code_examples: list[CollegeCodeExample] = Field(default_factory=list)
    practice_questions: list[CollegeTopicPracticeQA] = Field(default_factory=list)
    comparison_tables: list[ComparisonTable] = Field(default_factory=list)
    exam_writing_tip: str = Field(..., min_length=3)
    ppt_slides: list[CollegePptSlide] = Field(..., min_length=1)


class UniversityExamQuestion(StrictBaseModel):
    question_number: int = Field(..., ge=1)
    marks: int = Field(..., ge=5, le=7)
    topic_covered: str = Field(..., min_length=2)
    question_text_latex: str = Field(..., min_length=5)
    expected_length_pages: str = Field(..., min_length=3)
    answer_structure_hints: list[str] = Field(..., min_length=1)


class CollegeNotesDocument(StrictBaseModel):
    """Mode B (College / B.Tech) Notes & PPT Contract — 100% synced with `COLLEGE_NOTES_RESPONSE_SCHEMA`."""

    doc_type: Literal["college_notes"] = "college_notes"
    module_metadata: ModuleMetadata
    syllabus_check_sheet: list[SyllabusCheckItem] = Field(..., min_length=1)
    topics: list[CollegeTopic] = Field(..., min_length=1)
    possible_university_exam_questions: list[UniversityExamQuestion] = Field(..., min_length=1)

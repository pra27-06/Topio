from typing import Literal, Optional
from pydantic import Field

from app.schemas.common import (
    CodeBlock,
    DiagramReference,
    FlowchartBlock,
    NumericalExample,
    OutputLanguage,
    StrictBaseModel,
    TableBlock,
    ZeroSkipDerivation,
)


class SyllabusCheckItem(StrictBaseModel):
    """Tracks every topic found in uploaded syllabus/chapter PDFs at the start of College Notes."""

    topic_name: str = Field(..., min_length=2, max_length=140)
    coverage_status: Literal["covered_in_full", "covered_with_derivation", "conceptual_overview"]
    target_marks_weight: Literal["5_marks", "7_marks", "10_marks"]
    key_focus: str = Field(..., min_length=4, max_length=180)


class NewTermGlossaryItem(StrictBaseModel):
    term: str = Field(..., min_length=1, max_length=80)
    simple_meaning: str = Field(..., min_length=4, max_length=220)


class CollegeSubtopic(StrictBaseModel):
    subtopic_title: str = Field(..., min_length=3, max_length=140)
    slide_pacing: Literal["standard_3_slides", "compact_1_2_slides"] = Field(
        ...,
        description="PPT pacing directive: ~3 slides for normal sub-topics, 1-2 slides for small ones.",
    )
    exact_definition: str = Field(..., min_length=10)
    new_terms_explained: list[NewTermGlossaryItem] = Field(default_factory=list)
    detailed_explanation: str = Field(
        ...,
        min_length=40,
        description="Zero-fluff explanation calibrated for 5-7 mark university exam answers.",
    )
    derivations: list[ZeroSkipDerivation] = Field(default_factory=list)
    numerical_examples: list[NumericalExample] = Field(default_factory=list)
    tables: list[TableBlock] = Field(default_factory=list)
    code_blocks: list[CodeBlock] = Field(default_factory=list)
    diagrams: list[DiagramReference] = Field(default_factory=list)
    flowcharts: list[FlowchartBlock] = Field(default_factory=list)
    university_answer_tip: str = Field(..., min_length=5, max_length=240)


class CollegeMajorTopic(StrictBaseModel):
    topic_title: str = Field(..., min_length=3, max_length=150)
    estimated_page_depth: Literal["1.5_pages", "2_pages"] = "1.5_pages"
    subtopics: list[CollegeSubtopic] = Field(..., min_length=1)


class CollegeExamQuestion(StrictBaseModel):
    q_no: int = Field(..., ge=1)
    marks: Literal[5, 7, 10]
    question_text: str = Field(..., min_length=10)
    answer_outline_points: list[str] = Field(..., min_length=2)
    key_formula_or_diagram_note: Optional[str] = None


class CollegeNotesDocument(StrictBaseModel):
    """Mode B (General UG / B.Tech) Notes & PPT Contract — routed to Gemini 2.5 Flash."""

    doc_type: Literal["college_notes"] = "college_notes"
    subject: str = Field(..., min_length=2, max_length=100)
    language: OutputLanguage
    module_title: str = Field(..., min_length=3, max_length=160)
    syllabus_check_sheet: list[SyllabusCheckItem] = Field(..., min_length=1)
    major_topics: list[CollegeMajorTopic] = Field(..., min_length=1)
    possible_exam_questions: list[CollegeExamQuestion] = Field(..., min_length=3)

from typing import Literal, Optional
from pydantic import Field

from app.schemas.common import InteractiveMapSpec, StrictBaseModel


class PaperMetadata(StrictBaseModel):
    title: str = Field(..., min_length=3)
    class_level: str = Field(..., description="Class 6 to Class 12")
    subject: str = Field(..., min_length=2)
    total_marks: int = Field(..., gt=0)
    duration_minutes: int = Field(..., gt=0)
    difficulty: Literal["Easy", "Medium", "Board-Level"]
    chapters_covered: list[str] = Field(..., min_length=1)
    general_instructions: list[str] = Field(..., min_length=1)


class CbseOption(StrictBaseModel):
    label: Literal["(A)", "(B)", "(C)", "(D)"]
    text_latex: str = Field(..., min_length=1)


class MarkingStep(StrictBaseModel):
    step_number: int = Field(..., ge=1)
    value_point_latex: str = Field(..., min_length=1)
    marks_awarded: float = Field(..., gt=0)


class QuestionMarkingScheme(StrictBaseModel):
    """Nested inside Sections A-D main questions."""

    correct_option: Optional[Literal["(A)", "(B)", "(C)", "(D)"]] = None
    final_answer_latex: str = Field(..., min_length=1)
    steps: list[MarkingStep] = Field(..., min_length=1)
    common_student_mistake: Optional[str] = None


class SubMarkingScheme(StrictBaseModel):
    """Nested inside `or_alternative` and `case_study_sub_questions`."""

    final_answer_latex: str = Field(..., min_length=1)
    steps: list[MarkingStep] = Field(..., min_length=1)


class OrAlternative(StrictBaseModel):
    question_text_latex: str = Field(..., min_length=3)
    diagram_description: Optional[str] = None
    marking_scheme: SubMarkingScheme


class CaseOrAlternative(StrictBaseModel):
    question_text_latex: str = Field(..., min_length=3)
    marking_scheme: SubMarkingScheme


class CaseStudySubQuestion(StrictBaseModel):
    sub_label: str = Field(..., min_length=1, description="(i), (ii), or (iii)")
    marks: float = Field(..., gt=0)
    question_text_latex: str = Field(..., min_length=3)
    marking_scheme: SubMarkingScheme
    has_internal_choice: bool = False
    or_alternative: Optional[CaseOrAlternative] = None


class CbseQuestion(StrictBaseModel):
    question_number: int = Field(..., ge=1)
    question_type: Literal[
        "MCQ",
        "ASSERTION_REASON",
        "VERY_SHORT_ANSWER",
        "SHORT_ANSWER",
        "LONG_ANSWER",
        "CASE_STUDY",
    ]
    marks: float = Field(..., gt=0)
    bloom_level: Literal[
        "Remembering",
        "Understanding",
        "Applying",
        "Analyzing",
        "Evaluating",
        "Creating",
    ]
    is_competency_based: bool
    source_chapter: str = Field(..., min_length=1)
    question_text_latex: str = Field(..., min_length=3)
    assertion_text_latex: Optional[str] = None
    reason_text_latex: Optional[str] = None
    options: Optional[list[CbseOption]] = None
    diagram_description: Optional[str] = None
    marking_scheme: Optional[QuestionMarkingScheme] = None
    has_internal_choice: bool = False
    or_alternative: Optional[OrAlternative] = None
    case_study_sub_questions: Optional[list[CaseStudySubQuestion]] = None


class CbseSection(StrictBaseModel):
    section_id: Literal["A", "B", "C", "D", "E"]
    section_title: str = Field(..., min_length=3)
    section_instructions: str = Field(..., min_length=3)
    section_total_marks: int = Field(..., gt=0)
    questions: list[CbseQuestion] = Field(..., min_length=1)


class BlueprintVerification(StrictBaseModel):
    computed_total_marks: float = Field(..., gt=0)
    total_questions_count: int = Field(..., gt=0)
    competency_percentage: float = Field(..., ge=0, le=100)


class CbseQuestionPaperDocument(StrictBaseModel):
    """Mode A CBSE Blueprint Paper Contract — 100% synced with `CBSE_PAPER_RESPONSE_SCHEMA`."""

    doc_type: Literal["cbse_paper"] = "cbse_paper"
    paper_metadata: PaperMetadata
    sections: list[CbseSection] = Field(..., min_length=1)
    blueprint_verification: BlueprintVerification
    interactive_map: Optional[InteractiveMapSpec] = None

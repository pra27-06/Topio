from typing import Literal, Optional
from pydantic import Field

from app.schemas.common import DiagramReference, StrictBaseModel


class MarkingStep(StrictBaseModel):
    step_point: str = Field(..., min_length=2)
    marks_awarded: float = Field(..., gt=0)


class QuestionMarkingScheme(StrictBaseModel):
    """Nested directly inside each CbseQuestion; extracted onto a separate Answer Key page."""

    correct_answer: str = Field(..., min_length=1)
    step_marks: list[MarkingStep] = Field(..., min_length=1)
    or_choice_answer: Optional[str] = None


class CaseSubQuestion(StrictBaseModel):
    label: str = Field(..., min_length=1, max_length=10)
    text: str = Field(..., min_length=5)
    marks: int = Field(..., ge=1, le=2)


class CbseQuestion(StrictBaseModel):
    q_no: int = Field(..., ge=1)
    question_type: Literal["mcq", "assertion_reason", "short_answer", "long_answer", "case_study"]
    marks: int = Field(..., ge=1, le=5)
    prompt_text: str = Field(..., min_length=5)
    diagram: Optional[DiagramReference] = None
    mcq_options: Optional[list[str]] = Field(default=None, min_length=4, max_length=4)
    assertion: Optional[str] = None
    reason: Optional[str] = None
    case_passage: Optional[str] = None
    sub_questions: Optional[list[CaseSubQuestion]] = None
    has_internal_choice: bool = False
    or_choice_prompt: Optional[str] = None
    marking_scheme: QuestionMarkingScheme


class CbseSection(StrictBaseModel):
    section_code: Literal["A", "B", "C", "D", "E"]
    section_title: str = Field(..., min_length=3, max_length=100)
    instructions: str = Field(..., min_length=5, max_length=240)
    questions: list[CbseQuestion] = Field(..., min_length=1)


class PaperHeader(StrictBaseModel):
    class_level: int = Field(..., ge=6, le=12)
    subject: str = Field(..., min_length=2, max_length=80)
    max_marks: int = Field(..., gt=0)
    duration_minutes: int = Field(..., gt=0)
    difficulty: Literal["easy", "moderate", "board_standard", "hard"]


class CbseQuestionPaperDocument(StrictBaseModel):
    """Mode A CBSE Blueprint Paper Contract — routed to Gemini 2.5 Flash (max_output_tokens=16384)."""

    doc_type: Literal["cbse_paper"] = "cbse_paper"
    paper_header: PaperHeader
    general_instructions: list[str] = Field(..., min_length=2)
    sections: list[CbseSection] = Field(..., min_length=1)

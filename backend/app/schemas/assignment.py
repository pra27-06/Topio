from typing import Literal
from pydantic import Field

from app.schemas.common import OutputLanguage, StrictBaseModel


class AssignmentDerivationStep(StrictBaseModel):
    step_number: int = Field(..., ge=1)
    step_heading: str = Field(..., min_length=1, max_length=120)
    explanation: str = Field(..., min_length=2)
    equation_latex: str = Field(..., min_length=1)


class AssignmentQuestionSolution(StrictBaseModel):
    question_number: str = Field(..., min_length=1, max_length=32)
    question_text: str = Field(..., min_length=3)
    criteria_covered: list[str] = Field(default_factory=list)
    answer_points: list[str] = Field(..., min_length=1)
    derivation_steps: list[AssignmentDerivationStep] = Field(default_factory=list)
    final_answer: str = Field(..., min_length=1)


class AssignmentSolutionDocument(StrictBaseModel):
    """College Student Assignment Solutions Contract — concise, point-wise, verified answers + derivations."""

    doc_type: Literal["assignment_solutions"] = "assignment_solutions"
    assignment_title: str = Field(..., min_length=2, max_length=180)
    subject: str = Field(..., min_length=2, max_length=100)
    language: OutputLanguage
    criteria_summary: list[str] = Field(default_factory=list)
    questions: list[AssignmentQuestionSolution] = Field(..., min_length=1)

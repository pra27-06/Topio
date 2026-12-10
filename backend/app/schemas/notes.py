from typing import Literal, Optional
from pydantic import Field

from app.schemas.common import (
    CalloutBlock,
    DiagramReference,
    FlowchartBlock,
    FormulaBlock,
    InteractiveMapSpec,
    NumericalExample,
    OutputLanguage,
    StrictBaseModel,
    TableBlock,
    TopicQuickRecall,
    VisualGraphSpec,
)


class SubtopicQuestion(StrictBaseModel):
    """Mandatory inline check-question embedded directly inside each School sub-topic."""

    question_text: str = Field(..., min_length=8)
    marks: Literal[1, 2, 3, 4, 5]
    answer_text: str = Field(..., min_length=5)


class SchoolSubtopic(StrictBaseModel):
    subtopic_title: str = Field(..., min_length=3, max_length=140)
    slide_hint_title: str = Field(..., min_length=3, max_length=70)
    beginner_explanation: str = Field(
        ...,
        min_length=20,
        description="Zero-prior-knowledge explanation building up to board-exam mastery.",
    )
    core_concepts: list[str] = Field(..., min_length=1)
    exam_keywords: list[str] = Field(default_factory=list)
    callouts: list[CalloutBlock] = Field(default_factory=list)
    formulas: list[FormulaBlock] = Field(default_factory=list)
    worked_examples: list[NumericalExample] = Field(default_factory=list)
    tables: list[TableBlock] = Field(default_factory=list)
    diagrams: list[DiagramReference] = Field(default_factory=list)
    flowcharts: list[FlowchartBlock] = Field(default_factory=list)
    visual_graphs: list[VisualGraphSpec] = Field(default_factory=list)
    interactive_maps: list[InteractiveMapSpec] = Field(default_factory=list)
    quick_recall: Optional[TopicQuickRecall] = None
    subtopic_questions: list[SubtopicQuestion] = Field(
        ...,
        min_length=1,
        description="Every sub-topic MUST include at least 1 relevant practice question + answer.",
    )


class SchoolTopic(StrictBaseModel):
    topic_title: str = Field(..., min_length=3, max_length=140)
    zero_to_hero_intro: str = Field(
        ...,
        min_length=15,
        description="Intuitive hook assuming zero prior knowledge before diving into sub-topics.",
    )
    subtopics: list[SchoolSubtopic] = Field(..., min_length=1)


class SummarySlide(StrictBaseModel):
    """2 to 3 dedicated summary slides at the end of School Notes & PPT."""

    slide_title: str = Field(..., min_length=3, max_length=80)
    bullet_points: list[str] = Field(..., min_length=2, max_length=7)
    must_remember_formula_latex: Optional[str] = None


class MixedPracticeQuestion(StrictBaseModel):
    """End-of-chapter mixed practice set covering 2, 3, 4, and 5 mark questions."""

    q_no: int = Field(..., ge=1)
    marks: Literal[2, 3, 4, 5]
    question_text: str = Field(..., min_length=10)
    model_answer: str = Field(..., min_length=10)
    marking_points: list[str] = Field(..., min_length=1)


class SchoolNotesDocument(StrictBaseModel):
    """Mode A (CBSE Classes 6-12) Notes & PPT Contract — routed to OpenAI gpt-4o-mini."""

    doc_type: Literal["school_notes"] = "school_notes"
    class_level: int = Field(..., ge=6, le=12)
    subject: str = Field(..., min_length=2, max_length=80)
    language: OutputLanguage
    chapter_title: str = Field(..., min_length=3, max_length=160)
    learning_objectives: list[str] = Field(..., min_length=2, max_length=6)
    topics: list[SchoolTopic] = Field(..., min_length=1)
    summary_slides: list[SummarySlide] = Field(
        ...,
        min_length=2,
        max_length=3,
        description="Mandatory 2-3 slide recap at the end of the notes/deck.",
    )
    mixed_practice_questions: list[MixedPracticeQuestion] = Field(
        ...,
        min_length=4,
        description="Mixed practice questions spanning 2, 3, 4, and 5 marks.",
    )

from typing import Annotated, Optional, Union
from pydantic import Field

from app.schemas.assignment import AssignmentSolutionDocument
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import (
    BrandingConfig,
    ClassBand,
    DiagramAsset,
    GenerationMode,
    LLMModelName,
    OutputKind,
    OutputLanguage,
    StrictBaseModel,
)
from app.schemas.notes import SchoolNotesDocument

DocumentUnion = Annotated[
    Union[
        SchoolNotesDocument,
        CollegeNotesDocument,
        CheatSheetDocument,
        CbseQuestionPaperDocument,
        AssignmentSolutionDocument,
    ],
    Field(discriminator="doc_type"),
]


class GenerationMeta(StrictBaseModel):
    mode: GenerationMode
    class_level: Optional[int] = Field(default=None, ge=6, le=12)
    class_band: ClassBand
    subject: str
    language: OutputLanguage
    output_kind: OutputKind
    model_used: LLMModelName
    title: str = Field(..., min_length=3, max_length=160)
    source_chapters: list[str] = Field(default_factory=list)


class TopioRenderPayload(StrictBaseModel):
    """Master contract passed from the Multi-Model Router to Playwright PDF/PNG & python-pptx engines."""

    meta: GenerationMeta
    theme: ClassBand
    branding: BrandingConfig
    diagrams: list[DiagramAsset] = Field(default_factory=list)
    document: DocumentUnion

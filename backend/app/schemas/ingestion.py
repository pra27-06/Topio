from typing import Optional
from pydantic import Field

from app.schemas.common import DiagramAsset, StrictBaseModel


class ExtractedPage(StrictBaseModel):
    page_number: int = Field(..., ge=1)
    text: str
    detected_headings: list[str] = Field(default_factory=list)


class ExtractedPdfDocument(StrictBaseModel):
    pdf_index: int = Field(..., ge=0)
    filename: str
    sha256_hash: str
    chapter_title: str
    page_count: int = Field(..., ge=1)
    full_text: str
    pages: list[ExtractedPage] = Field(default_factory=list)


class PromptDiagramItem(StrictBaseModel):
    """Lightweight descriptor passed into `<available_pdf_diagrams>` prompt blocks."""

    id: str
    description: str


class IngestResponse(StrictBaseModel):
    combined_hash: str
    pdf_count: int = Field(..., ge=1)
    documents: list[ExtractedPdfDocument]
    diagrams: list[DiagramAsset] = Field(default_factory=list)
    available_pdf_diagrams: list[PromptDiagramItem] = Field(default_factory=list)
    combined_text_for_prompt: str

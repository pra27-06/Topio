from typing import Literal, Optional
from pydantic import Field, model_validator

from app.schemas.common import (
    BrandingConfig,
    DiagramAsset,
    GenerationMode,
    OutputKind,
    OutputLanguage,
    StrictBaseModel,
)
from app.schemas.envelope import TopioRenderPayload
from app.schemas.ingestion import ExtractedQuestionItem


class ChapterInput(StrictBaseModel):
    name: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)


class GenerateRequest(StrictBaseModel):
    mode: GenerationMode
    class_level: Optional[int] = Field(default=None, ge=6, le=12)
    subject: str = Field(..., min_length=2, max_length=100)
    language: OutputLanguage = OutputLanguage.FORMAL_ENGLISH
    output_kind: OutputKind
    blueprint_id: Optional[str] = None
    total_marks: int = Field(default=40, ge=5, le=100)
    difficulty: Literal["Easy", "Medium", "Board-Level"] = "Board-Level"
    input_pdf_hashes: list[str] = Field(..., min_length=1)
    chapters: list[ChapterInput] = Field(..., min_length=1)
    combined_text: Optional[str] = None
    reference_paper_text: Optional[str] = None
    reference_paper_hashes: list[str] = Field(default_factory=list)
    map_chapters: list[str] = Field(default_factory=list)
    ingestion_diagrams: list[DiagramAsset] = Field(default_factory=list)
    extracted_questions: list[ExtractedQuestionItem] = Field(default_factory=list)
    university: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[str] = None
    unit_code: Optional[str] = None
    branding: BrandingConfig = Field(default_factory=BrandingConfig)

    @model_validator(mode="after")
    def validate_v1_mode_rules(self) -> "GenerateRequest":
        if self.mode == GenerationMode.COLLEGE_UG:
            if self.output_kind == OutputKind.SCHOOL_NOTES:
                raise ValueError("school_notes requires mode='school_cbse'.")
        if self.mode == GenerationMode.SCHOOL_CBSE:
            if self.class_level is None:
                raise ValueError("class_level (6-12) is required when mode='school_cbse'.")
            if self.output_kind == OutputKind.COLLEGE_NOTES:
                raise ValueError("college_notes requires mode='college_ug'.")
        return self


class ExportUrls(StrictBaseModel):
    pdf_url: Optional[str] = None
    pptx_url: Optional[str] = None
    png_url: Optional[str] = None


class GenerateResponse(StrictBaseModel):
    request_hash: str
    job_id: Optional[str] = None
    cache_hit: bool
    quota_remaining: Optional[int] = None
    daily_limit: Optional[int] = None
    exports: ExportUrls = Field(default_factory=ExportUrls)
    payload: TopioRenderPayload


class GenerateJobStartResponse(StrictBaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    stage: str


class GenerateJobStatusResponse(StrictBaseModel):
    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    stage: str
    result: Optional[GenerateResponse] = None
    error: Optional[str] = None
    error_code: Optional[int] = None

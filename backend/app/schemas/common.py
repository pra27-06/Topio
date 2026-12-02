from enum import Enum
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictBaseModel(BaseModel):
    """Base model enforcing strict schema validation (additionalProperties: false)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class GenerationMode(str, Enum):
    SCHOOL_CBSE = "school_cbse"
    COLLEGE_UG = "college_ug"


class ClassBand(str, Enum):
    CLASSES_6_8 = "classes_6_8"
    CLASSES_9_12 = "classes_9_12"
    COLLEGE = "college"


class OutputLanguage(str, Enum):
    ENGLISH = "english"
    HINGLISH = "hinglish"


class OutputKind(str, Enum):
    SCHOOL_NOTES = "school_notes"
    COLLEGE_NOTES = "college_notes"
    CHEAT_SHEET = "cheat_sheet"
    CBSE_PAPER = "cbse_paper"


class LLMModelName(str, Enum):
    GPT_4O_MINI = "gpt-4o-mini"
    GEMINI_2_5_FLASH = "gemini-2.5-flash"


class DiagramSourceType(str, Enum):
    PDF_CROP = "pdf_crop"
    WEB_SEARCH = "web_search"


class DiagramAsset(StrictBaseModel):
    """Resolved visual asset (either PyMuPDF PDF crop or web_image_fetcher download).

    Stored in the envelope's `diagrams` manifest; never printed as raw IDs in PDF/PPTX.
    """

    diagram_id: str = Field(..., description="Internal asset handle, e.g. diag_0_1 or web_0_1.")
    source_type: DiagramSourceType
    source_pdf_index: Optional[int] = Field(default=None, ge=0)
    page_number: Optional[int] = Field(default=None, ge=1)
    bbox: Optional[list[float]] = Field(default=None, min_length=4, max_length=4)
    storage_path: str = Field(..., description="Supabase Storage path to the PNG/JPEG image.")
    width_px: int = Field(..., gt=0)
    height_px: int = Field(..., gt=0)
    ocr_caption: Optional[str] = None
    search_query: Optional[str] = None
    source_url: Optional[str] = None


class DiagramReference(StrictBaseModel):
    """LLM-emitted diagram pointer.

    Rule:
    - Prefer `source_type='pdf_crop'` with a valid `diagram_id` from uploaded PDFs.
    - If no matching diagram exists in the uploaded PDFs, set `source_type='web_search'`
      and provide a clean educational `diagram_search_query` for `web_image_fetcher.py`.
    - Renderers embed the resolved image bytes and `caption`; `diagram_id` is NEVER printed.
    """

    source_type: DiagramSourceType
    diagram_id: Optional[str] = Field(
        default=None,
        description="Must match an extracted PDF diagram_id (e.g. diag_0_1) when source_type is pdf_crop.",
    )
    diagram_search_query: Optional[str] = Field(
        default=None,
        description="Clean educational image search query when source_type is web_search.",
    )
    caption: str = Field(..., min_length=3, max_length=220)
    exam_relevance_note: Optional[str] = Field(default=None, max_length=220)

    @model_validator(mode="after")
    def validate_diagram_source(self) -> "DiagramReference":
        if self.source_type == DiagramSourceType.PDF_CROP and not self.diagram_id:
            raise ValueError("diagram_id is required when source_type is 'pdf_crop'.")
        if self.source_type == DiagramSourceType.WEB_SEARCH and not self.diagram_search_query:
            raise ValueError("diagram_search_query is required when source_type is 'web_search'.")
        return self


class CalloutBlock(StrictBaseModel):
    callout_type: Literal["exam_tip", "definition", "warning", "real_life"]
    title: str = Field(..., min_length=2, max_length=100)
    body: str = Field(..., min_length=5)


class FormulaVariable(StrictBaseModel):
    symbol_latex: str = Field(..., min_length=1)
    meaning: str = Field(..., min_length=2)


class FormulaBlock(StrictBaseModel):
    label: str = Field(..., min_length=2, max_length=120)
    latex: str = Field(..., min_length=1)
    variables: list[FormulaVariable] = Field(default_factory=list)


class DerivationStep(StrictBaseModel):
    step_no: int = Field(..., ge=1)
    explanation: str = Field(..., min_length=3)
    equation_latex: Optional[str] = None


class ZeroSkipDerivation(StrictBaseModel):
    title: str = Field(..., min_length=3, max_length=140)
    steps: list[DerivationStep] = Field(..., min_length=1)
    final_result_latex: Optional[str] = None


class NumericalExample(StrictBaseModel):
    problem_statement: str = Field(..., min_length=5)
    given_data: list[str] = Field(default_factory=list)
    solution_steps: list[str] = Field(..., min_length=1)
    final_answer: str = Field(..., min_length=1)


class TableBlock(StrictBaseModel):
    caption: str = Field(..., min_length=2, max_length=140)
    headers: list[str] = Field(..., min_length=2)
    rows: list[list[str]] = Field(..., min_length=1)


class FlowchartNode(StrictBaseModel):
    id: str = Field(..., min_length=1, max_length=24)
    label: str = Field(..., min_length=1, max_length=55)


class FlowchartEdge(StrictBaseModel):
    from_id: str = Field(..., min_length=1, max_length=24)
    to_id: str = Field(..., min_length=1, max_length=24)
    label: Optional[str] = Field(default=None, max_length=30)


class FlowchartBlock(StrictBaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    direction: Literal["LR", "TD"] = "TD"
    nodes: list[FlowchartNode] = Field(..., min_length=2, max_length=8)
    edges: list[FlowchartEdge] = Field(..., min_length=1)


class CodeBlock(StrictBaseModel):
    language: str = Field(..., min_length=1, max_length=32)
    code: str = Field(..., min_length=1)
    caption: str = Field(..., min_length=2, max_length=140)


class BrandingConfig(StrictBaseModel):
    enabled: bool = False
    institute_name: Optional[str] = None
    header_text: Optional[str] = None
    watermark_text: Optional[str] = None
    logo_storage_path: Optional[str] = None

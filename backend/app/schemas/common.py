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
    FORMAL_ENGLISH = "Formal English"
    HINGLISH = "Hinglish"


class OutputKind(str, Enum):
    SCHOOL_NOTES = "school_notes"
    COLLEGE_NOTES = "college_notes"
    CHEAT_SHEET = "cheat_sheet"
    CBSE_PAPER = "cbse_paper"
    ASSIGNMENT_SOLUTIONS = "assignment_solutions"


class LLMModelName(str, Enum):
    GPT_4O_MINI = "gpt-4o-mini"
    GEMINI_2_5_FLASH = "gemini-2.5-flash"
    GEMINI_3_FLASH_PREVIEW = "gemini-3-flash-preview"
    GEMINI_3_1_FLASH_LITE_PREVIEW = "gemini-3.1-flash-lite-preview"
    GEMINI_3_1_FLASH_LITE = "gemini-3.1-flash-lite"
    GEMINI_3_5_FLASH = "gemini-3.5-flash"
    GEMINI_3_5_FLASH_LITE = "gemini-3.5-flash-lite"
    GEMINI_3_8_FLASH = "gemini-3.8-flash"
    GEMINI_4_HYDROGEN = "gemini-4-hydrogen"
    GEMINI_FLASH_LATEST = "gemini-flash-latest"
    GEMINI_FLASH_LITE_LATEST = "gemini-flash-lite-latest"
    GEMINI_3_1_PRO_PREVIEW = "gemini-3.1-pro-preview"


class DiagramSourceType(str, Enum):
    PDF_CROP = "pdf_crop"
    WEB_SEARCH = "web_search"


class DiagramAsset(StrictBaseModel):
    """Resolved visual asset (either PyMuPDF PDF crop or web_image_fetcher download).

    Stored in the envelope's `diagrams` manifest; raw IDs are never printed in PDF/PPTX.
    """

    diagram_id: str = Field(..., description="Internal asset handle, e.g. diag_0_1 or web_0_1.")
    source_type: DiagramSourceType
    source_pdf_index: Optional[int] = Field(default=None, ge=0)
    page_number: Optional[int] = Field(default=None, ge=1)
    bbox: Optional[list[float]] = Field(default=None, min_length=4, max_length=4)
    storage_path: str = Field(..., description="Local path or Supabase Storage path to the PNG.")
    width_px: int = Field(..., gt=0)
    height_px: int = Field(..., gt=0)
    ocr_caption: Optional[str] = None
    search_query: Optional[str] = None
    source_url: Optional[str] = None


class DiagramReference(StrictBaseModel):
    """LLM-emitted diagram pointer synced 100% with `cbse_and_college.py`.

    Populate EITHER `pdf_diagram_id` (if present in <available_pdf_diagrams>) OR
    `web_search_query` (resolved by `web_image_fetcher.py`), never both.
    """

    pdf_diagram_id: Optional[str] = Field(
        default=None,
        description="Exact diagram ID from <available_pdf_diagrams>, or null.",
    )
    web_search_query: Optional[str] = Field(
        default=None,
        description="Specific textbook image search query if not in PDF, or null.",
    )
    caption: str = Field(..., min_length=1, max_length=240)

    @model_validator(mode="after")
    def validate_exclusive_source(self) -> "DiagramReference":
        has_pdf = bool(self.pdf_diagram_id)
        has_web = bool(self.web_search_query)
        if has_pdf and has_web:
            raise ValueError("Populate either pdf_diagram_id or web_search_query, never both.")
        if not has_pdf and not has_web:
            raise ValueError("One of pdf_diagram_id or web_search_query must be populated.")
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


class BrandingConfig(StrictBaseModel):
    enabled: bool = False
    institute_name: Optional[str] = None
    header_text: Optional[str] = None
    watermark_text: Optional[str] = None
    include_logo: bool = False
    logo_storage_path: Optional[str] = None
    logo_data_url: Optional[str] = Field(default=None, max_length=600_000)


class XYPoint(StrictBaseModel):
    x: float
    y: float


class VisualGraphCurve(StrictBaseModel):
    label: str = Field(..., min_length=1, max_length=80)
    expression: Optional[str] = Field(
        default=None,
        description="Math expression in x (e.g. 'x^3 - 2*x - 5' or 'sin(x)'), or null when using points.",
    )
    points: list[XYPoint] = Field(default_factory=list)
    color: Literal["cyan", "orange", "emerald", "violet", "rose"] = "cyan"
    dashed: bool = False


class VisualGraphPoint(StrictBaseModel):
    x: float
    y: float
    label: str = Field(..., min_length=1, max_length=60)
    color: Literal["cyan", "orange", "emerald", "violet", "rose"] = "emerald"


class VisualGraphShadedRegion(StrictBaseModel):
    curve_index: int = Field(default=0, ge=0)
    a: float
    b: float
    slices: int = Field(default=4, ge=1, le=24)
    mode: Literal["smooth", "trapezoids", "simpson"] = "trapezoids"


class VisualGraphSpec(StrictBaseModel):
    graph_id: str = Field(..., min_length=1, max_length=32)
    title: str = Field(..., min_length=2, max_length=120)
    subtitle: str = Field(default="", max_length=200)
    graph_kind: Literal["function_plot", "data_plot"] = "function_plot"
    x_label: str = Field(default="x", max_length=40)
    y_label: str = Field(default="y", max_length=40)
    x_min: float = -5.0
    x_max: float = 5.0
    y_min: float = -5.0
    y_max: float = 5.0
    curves: list[VisualGraphCurve] = Field(..., min_length=1)
    highlight_points: list[VisualGraphPoint] = Field(default_factory=list)
    shaded_region: Optional[VisualGraphShadedRegion] = None
    interactive_tangent_x: Optional[float] = None
    slope_field_dy_dx: Optional[str] = None
    plot_style: Literal["line", "scatter", "bar"] = "line"
    key_takeaway: str = Field(default="", max_length=260)


class LatLonPoint(StrictBaseModel):
    lat: float = Field(..., ge=-85.0, le=85.0)
    lon: float = Field(..., ge=-180.0, le=180.0)


class InteractiveMapMarker(StrictBaseModel):
    marker_id: str = Field(..., min_length=1, max_length=32)
    label: str = Field(..., min_length=1, max_length=90)
    category: str = Field(default="Location", max_length=40)
    lat: float = Field(..., ge=-85.0, le=85.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    description: str = Field(..., min_length=2, max_length=260)
    exam_significance: str = Field(default="", max_length=220)


class InteractiveMapRoute(StrictBaseModel):
    label: str = Field(..., min_length=1, max_length=90)
    points: list[LatLonPoint] = Field(..., min_length=2)
    color: Literal["cyan", "orange", "emerald", "violet", "rose"] = "orange"


class InteractiveMapZone(StrictBaseModel):
    label: str = Field(..., min_length=1, max_length=90)
    points: list[LatLonPoint] = Field(..., min_length=3)
    color: Literal["cyan", "orange", "emerald", "violet", "rose"] = "emerald"


class InteractiveMapSpec(StrictBaseModel):
    map_id: str = Field(..., min_length=1, max_length=32)
    title: str = Field(..., min_length=2, max_length=120)
    region: Literal["india", "world"] = "india"
    center_lat: float = Field(default=22.5, ge=-85.0, le=85.0)
    center_lon: float = Field(default=79.0, ge=-180.0, le=180.0)
    initial_zoom: float = Field(default=1.0, ge=0.5, le=8.0)
    markers: list[InteractiveMapMarker] = Field(..., min_length=1)
    routes: list[InteractiveMapRoute] = Field(default_factory=list)
    zones: list[InteractiveMapZone] = Field(default_factory=list)
    study_tip: str = Field(default="", max_length=240)


class TopicQuickRecall(StrictBaseModel):
    visual_mental_picture: str = Field(..., min_length=3, max_length=260)
    when_to_use: str = Field(..., min_length=3, max_length=260)
    mistake_to_avoid: str = Field(..., min_length=3, max_length=260)

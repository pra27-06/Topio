from typing import Literal, Optional
from pydantic import Field

from app.schemas.common import ClassBand, DiagramReference, StrictBaseModel, TableBlock


class CheatFormulaCard(StrictBaseModel):
    name: str = Field(..., min_length=2, max_length=90)
    latex: str = Field(..., min_length=1)
    condition_or_unit: str = Field(..., min_length=1, max_length=120)


class CheatDefinition(StrictBaseModel):
    term: str = Field(..., min_length=2, max_length=80)
    concise_definition: str = Field(..., min_length=5, max_length=280)


class CheatTopicRevision(StrictBaseModel):
    topic_name: str = Field(..., min_length=2, max_length=100)
    summary_points: list[str] = Field(..., min_length=2, max_length=6)
    key_equation_or_flow: Optional[str] = Field(None, max_length=200)


class CheatSheetDocument(StrictBaseModel):
    """9:16 Vertical Mobile-Friendly Deep Revision Cheat Sheet — Always Simple English, PDF & PNG."""

    doc_type: Literal["cheat_sheet"] = "cheat_sheet"
    aspect_ratio: Literal["9:16"] = "9:16"
    language: Literal["Simple English"] = "Simple English"
    export_formats: list[Literal["pdf", "png"]] = Field(default_factory=lambda: ["pdf", "png"])
    title: str = Field(..., min_length=3, max_length=120)
    subject: str = Field(..., min_length=2, max_length=80)
    class_band: ClassBand
    topic_revisions: list[CheatTopicRevision] = Field(default_factory=list, max_length=10)
    formula_cards: list[CheatFormulaCard] = Field(default_factory=list, max_length=12)
    key_definitions: list[CheatDefinition] = Field(..., min_length=2, max_length=16)
    high_yield_points: list[str] = Field(..., min_length=3, max_length=18)
    mini_diagrams: list[DiagramReference] = Field(default_factory=list, max_length=3)
    quick_comparison_table: Optional[TableBlock] = None
    extra_comparison_tables: list[TableBlock] = Field(default_factory=list, max_length=2)
    exam_traps_or_mnemonics: list[str] = Field(default_factory=list, max_length=10)

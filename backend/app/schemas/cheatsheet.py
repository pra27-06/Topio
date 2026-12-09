from typing import Literal, Optional
from pydantic import Field

from app.schemas.common import ClassBand, DiagramReference, StrictBaseModel, TableBlock


class CheatFormulaCard(StrictBaseModel):
    name: str = Field(..., min_length=2, max_length=90)
    latex: str = Field(..., min_length=1)
    condition_or_unit: str = Field(..., min_length=1, max_length=120)


class CheatDefinition(StrictBaseModel):
    term: str = Field(..., min_length=2, max_length=100)
    concise_definition: str = Field(..., min_length=5, max_length=360)


class CheatTopicRevision(StrictBaseModel):
    topic_name: str = Field(..., min_length=2, max_length=120)
    summary_points: list[str] = Field(..., min_length=2, max_length=6)
    key_equation_or_flow: Optional[str] = Field(None, max_length=260)


class CheatCodeSyntaxItem(StrictBaseModel):
    title: str = Field(..., min_length=2, max_length=100)
    language: str = Field(default="C++", min_length=1, max_length=24)
    syntax_snippet: str = Field(..., min_length=5, max_length=1500)
    purpose_note: str = Field(..., min_length=3, max_length=260)


class CheatSheetDocument(StrictBaseModel):
    """Vertical A4 Deep Revision Poster — Always Simple English, A4 PDF & High-DPI PNG."""

    doc_type: Literal["cheat_sheet"] = "cheat_sheet"
    aspect_ratio: Literal["A4", "9:16"] = "A4"
    language: Literal["Simple English"] = "Simple English"
    export_formats: list[Literal["pdf", "png"]] = Field(default_factory=lambda: ["pdf", "png"])
    title: str = Field(..., min_length=3, max_length=120)
    subject: str = Field(..., min_length=2, max_length=80)
    class_band: ClassBand
    topic_revisions: list[CheatTopicRevision] = Field(default_factory=list, max_length=10)
    code_syntax_blocks: list[CheatCodeSyntaxItem] = Field(default_factory=list, max_length=6)
    formula_cards: list[CheatFormulaCard] = Field(default_factory=list, max_length=12)
    key_definitions: list[CheatDefinition] = Field(..., min_length=2, max_length=16)
    high_yield_points: list[str] = Field(..., min_length=3, max_length=18)
    mini_diagrams: list[DiagramReference] = Field(default_factory=list, max_length=4)
    quick_comparison_table: Optional[TableBlock] = None
    extra_comparison_tables: list[TableBlock] = Field(default_factory=list, max_length=2)
    exam_traps_or_mnemonics: list[str] = Field(default_factory=list, max_length=10)

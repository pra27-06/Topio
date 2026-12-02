"""Multi-Model LLM Router (Supports 100% Free Gemini-Only Default + Optional Hybrid OpenAI).

- When `LLM_PROVIDER_MODE == "gemini_only"` (default) OR `OPENAI_API_KEY` is empty:
    * All 4 pipelines (`school_notes`, `cheat_sheet`, `cbse_paper`, `college_notes`)
      route to Google Gemini (`gemini-2.5-flash`).
- When `LLM_PROVIDER_MODE == "hybrid"` AND `OPENAI_API_KEY` is configured:
    * `school_notes` & `cheat_sheet` -> OpenAI (`gpt-4o-mini`)
    * `cbse_paper` & `college_notes` -> Google Gemini (`gemini-2.5-flash`)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.schemas.common import ClassBand, LLMModelName, OutputKind
from app.schemas.envelope import DocumentUnion
from app.services.llm.gemini_client import GeminiLLMClient
from app.services.llm.openai_client import OpenAILLMClient
from app.services.llm.validators import (
    validate_cbse_paper_blueprint,
    validate_cheat_sheet,
    validate_college_notes,
    validate_school_notes,
)


class LLMGenerationError(RuntimeError):
    """Raised when an LLM fails schema or domain validation even after repair retry."""

    def __init__(self, message: str, errors: list[str] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or []


@dataclass
class RouterRequest:
    output_kind: OutputKind
    class_level: Optional[int]
    class_band: ClassBand
    subject: str
    language: str
    chapters: list[dict[str, str]]
    combined_text: str
    available_pdf_diagrams: list[dict[str, str]]
    total_marks: int = 40
    difficulty: str = "Board-Level"


def select_model(output_kind: OutputKind, settings: Optional[Settings] = None) -> LLMModelName:
    cfg = settings or get_settings()
    if output_kind in (OutputKind.CBSE_PAPER, OutputKind.COLLEGE_NOTES):
        return LLMModelName.GEMINI_2_5_FLASH

    if output_kind in (OutputKind.SCHOOL_NOTES, OutputKind.CHEAT_SHEET):
        use_openai = cfg.llm_provider_mode == "hybrid" and bool(cfg.openai_api_key.strip())
        return LLMModelName.GPT_4O_MINI if use_openai else LLMModelName.GEMINI_2_5_FLASH

    raise ValueError(f"Unsupported output_kind: {output_kind}")


class LLMRouter:
    """Orchestrates Gemini-only or Hybrid generation with validation & 1 repair retry."""

    def __init__(
        self,
        openai_client: Optional[OpenAILLMClient] = None,
        gemini_client: Optional[GeminiLLMClient] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._openai_client = openai_client
        self._gemini_client = gemini_client
        self._settings = settings or get_settings()

    def _get_openai(self) -> OpenAILLMClient:
        if self._openai_client is None:
            self._openai_client = OpenAILLMClient()
        return self._openai_client

    def _get_gemini(self) -> GeminiLLMClient:
        if self._gemini_client is None:
            self._gemini_client = GeminiLLMClient()
        return self._gemini_client

    async def _invoke_once(
        self,
        req: RouterRequest,
        model_used: LLMModelName,
        repair_errors: list[str] | None = None,
    ) -> tuple[DocumentUnion, list[str]]:
        kind = req.output_kind

        if kind == OutputKind.SCHOOL_NOTES:
            if req.class_level is None:
                raise ValueError("class_level (6-12) is required for school_notes.")
            client = (
                self._get_openai()
                if model_used == LLMModelName.GPT_4O_MINI
                else self._get_gemini()
            )
            doc = await client.generate_school_notes(
                class_level=req.class_level,
                subject=req.subject,
                language=req.language,
                source_text=req.combined_text,
                available_pdf_diagrams=req.available_pdf_diagrams,
                repair_errors=repair_errors,
            )
            return doc, validate_school_notes(doc)

        if kind == OutputKind.CHEAT_SHEET:
            client = (
                self._get_openai()
                if model_used == LLMModelName.GPT_4O_MINI
                else self._get_gemini()
            )
            doc = await client.generate_cheat_sheet(
                class_band=req.class_band,
                subject=req.subject,
                source_text=req.combined_text,
                available_pdf_diagrams=req.available_pdf_diagrams,
                repair_errors=repair_errors,
            )
            return doc, validate_cheat_sheet(doc)

        if kind == OutputKind.CBSE_PAPER:
            if req.class_level is None:
                raise ValueError("class_level (6-12) is required for cbse_paper.")
            doc = await self._get_gemini().generate_cbse_paper(
                class_level=f"Class {req.class_level}",
                subject=req.subject,
                total_marks=req.total_marks,
                difficulty=req.difficulty,
                chapters=req.chapters,
                repair_errors=repair_errors,
            )
            return doc, validate_cbse_paper_blueprint(doc, expected_total_marks=req.total_marks)

        if kind == OutputKind.COLLEGE_NOTES:
            doc = await self._get_gemini().generate_college_notes(
                syllabus_or_chapter_text=req.combined_text,
                language_mode=req.language,
                subject_name=req.subject,
                available_pdf_diagrams=req.available_pdf_diagrams,
                repair_errors=repair_errors,
            )
            return doc, validate_college_notes(doc)

        raise ValueError(f"Unsupported output_kind: {kind}")

    async def generate(self, req: RouterRequest) -> tuple[DocumentUnion, LLMModelName]:
        model_used = select_model(req.output_kind, self._settings)
        last_errors: list[str] = []

        for attempt in range(2):  # Initial attempt + at most 1 targeted repair retry
            repair = last_errors if attempt == 1 else None
            try:
                doc, errors = await self._invoke_once(
                    req,
                    model_used=model_used,
                    repair_errors=repair,
                )
                if not errors:
                    return doc, model_used
                last_errors = errors
            except ValidationError as exc:
                last_errors = [f"Schema validation error: {exc}"]
            except ValueError as exc:
                if "is required for" in str(exc) or "Unsupported" in str(exc):
                    raise
                last_errors = [str(exc)]

        raise LLMGenerationError(
            f"Generation failed validation after repair retry for {req.output_kind.value}.",
            errors=last_errors,
        )

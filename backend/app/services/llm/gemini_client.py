"""Google Gemini (`gemini-2.5-flash`) Structured Outputs Client via `google-genai` SDK."""

from __future__ import annotations

from typing import Optional

from google import genai
from google.genai import types

from app.core.config import get_settings
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import ClassBand
from app.schemas.notes import SchoolNotesDocument
from app.services.llm.prompts.cbse_and_college import (
    CBSE_PAPER_PROMPT,
    CBSE_PAPER_RESPONSE_SCHEMA,
    COLLEGE_NOTES_PROMPT,
    COLLEGE_NOTES_RESPONSE_SCHEMA,
    build_cbse_user_prompt,
    build_college_user_prompt,
)
from app.services.llm.prompts.cheat_sheet import (
    CHEATSHEET_9_16_PROMPT,
    build_cheat_sheet_user_prompt,
)
from app.services.llm.prompts.school_notes import (
    SCHOOL_NOTES_PROMPT,
    build_school_notes_user_prompt,
)


def _append_repair_feedback(user_prompt: str, repair_errors: list[str] | None, header: str) -> str:
    if not repair_errors:
        return user_prompt
    errors_block = "\n".join(f"- {err}" for err in repair_errors)
    return (
        f"{user_prompt}\n\n<validation_errors_to_fix>\n"
        f"{header}\n{errors_block}\n</validation_errors_to_fix>"
    )


class GeminiLLMClient:
    """Async Gemini 2.5 Flash client supporting all 4 Topio v1 pipelines."""

    def __init__(
        self,
        client: Optional[genai.Client] = None,
        model: Optional[str] = None,
        max_output_tokens: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        self._model = model or settings.gemini_model
        self._max_output_tokens = max_output_tokens or settings.gemini_max_output_tokens
        if client is not None:
            self._client = client
        else:
            if not settings.gemini_api_key:
                raise RuntimeError("GEMINI_API_KEY is not configured.")
            self._client = genai.Client(api_key=settings.gemini_api_key)

    async def generate_school_notes(
        self,
        *,
        class_level: int,
        subject: str,
        language: str,
        source_text: str,
        available_pdf_diagrams: list[dict[str, str]] | None = None,
        repair_errors: list[str] | None = None,
    ) -> SchoolNotesDocument:
        user_prompt = build_school_notes_user_prompt(
            class_level=class_level,
            subject=subject,
            language=language,
            source_text=source_text,
            available_pdf_diagrams=available_pdf_diagrams,
        )
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed strict validation. Fix ALL of these issues:",
        )

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SCHOOL_NOTES_PROMPT,
                temperature=0.25,
                max_output_tokens=self._max_output_tokens,
                response_mime_type="application/json",
                response_schema=SchoolNotesDocument,
            ),
        )
        text = getattr(response, "text", None)
        if not text:
            raise ValueError("Gemini returned an empty response for SchoolNotesDocument.")
        return SchoolNotesDocument.model_validate_json(text)

    async def generate_cheat_sheet(
        self,
        *,
        class_band: ClassBand,
        subject: str,
        source_text: str,
        available_pdf_diagrams: list[dict[str, str]] | None = None,
        repair_errors: list[str] | None = None,
    ) -> CheatSheetDocument:
        user_prompt = build_cheat_sheet_user_prompt(
            class_band=class_band,
            subject=subject,
            source_text=source_text,
            available_pdf_diagrams=available_pdf_diagrams,
        )
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed strict validation. Fix ALL of these issues:",
        )

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=CHEATSHEET_9_16_PROMPT,
                temperature=0.2,
                max_output_tokens=self._max_output_tokens,
                response_mime_type="application/json",
                response_schema=CheatSheetDocument,
            ),
        )
        text = getattr(response, "text", None)
        if not text:
            raise ValueError("Gemini returned an empty response for CheatSheetDocument.")
        return CheatSheetDocument.model_validate_json(text)

    async def generate_cbse_paper(
        self,
        *,
        class_level: str,
        subject: str,
        total_marks: int,
        difficulty: str,
        chapters: list[dict[str, str]],
        repair_errors: list[str] | None = None,
    ) -> CbseQuestionPaperDocument:
        user_prompt = build_cbse_user_prompt(
            class_level=class_level,
            subject=subject,
            total_marks=total_marks,
            difficulty=difficulty,
            chapters=chapters,
        )
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed CBSE blueprint/arithmetic validation. Fix ALL of these:",
        )

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=CBSE_PAPER_PROMPT,
                temperature=0.35,
                max_output_tokens=self._max_output_tokens,
                response_mime_type="application/json",
                response_schema=CBSE_PAPER_RESPONSE_SCHEMA,
            ),
        )
        text = getattr(response, "text", None)
        if not text:
            raise ValueError("Gemini returned an empty response for CbseQuestionPaperDocument.")
        return CbseQuestionPaperDocument.model_validate_json(text)

    async def generate_college_notes(
        self,
        *,
        syllabus_or_chapter_text: str,
        language_mode: str = "Formal English",
        subject_name: str | None = None,
        available_pdf_diagrams: list[dict[str, str]] | None = None,
        repair_errors: list[str] | None = None,
    ) -> CollegeNotesDocument:
        user_prompt = build_college_user_prompt(
            syllabus_or_chapter_text=syllabus_or_chapter_text,
            language_mode=language_mode,
            subject_name=subject_name,
            available_pdf_diagrams=available_pdf_diagrams,
        )
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed strict validation. Fix ALL of these issues:",
        )

        response = await self._client.aio.models.generate_content(
            model=self._model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=COLLEGE_NOTES_PROMPT,
                temperature=0.2,
                max_output_tokens=self._max_output_tokens,
                response_mime_type="application/json",
                response_schema=COLLEGE_NOTES_RESPONSE_SCHEMA,
            ),
        )
        text = getattr(response, "text", None)
        if not text:
            raise ValueError("Gemini returned an empty response for CollegeNotesDocument.")
        return CollegeNotesDocument.model_validate_json(text)

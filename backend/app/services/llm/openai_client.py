"""OpenAI (`gpt-4o-mini`) Structured Outputs Client for School Notes & 9:16 Cheat Sheets."""

from __future__ import annotations

from typing import Optional

from openai import AsyncOpenAI
from openai.lib._pydantic import to_strict_json_schema

from app.core.config import get_settings
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.common import ClassBand
from app.schemas.notes import SchoolNotesDocument
from app.services.llm.normalizer import normalize_and_validate
from app.services.llm.prompts.cheat_sheet import (
    CHEATSHEET_9_16_PROMPT,
    build_cheat_sheet_user_prompt,
)
from app.services.llm.prompts.school_notes import (
    SCHOOL_NOTES_PROMPT,
    build_school_notes_user_prompt,
)

_SCHOOL_NOTES_JSON_SCHEMA = to_strict_json_schema(SchoolNotesDocument)
_CHEAT_SHEET_JSON_SCHEMA = to_strict_json_schema(CheatSheetDocument)


class OpenAILLMClient:
    """Async OpenAI client enforcing strict JSON Schema Structured Outputs."""

    def __init__(
        self,
        client: Optional[AsyncOpenAI] = None,
        model: Optional[str] = None,
    ) -> None:
        settings = get_settings()
        self._model = model or settings.openai_model
        if client is not None:
            self._client = client
        else:
            if not settings.openai_api_key:
                raise RuntimeError("OPENAI_API_KEY is not configured.")
            self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def generate_school_notes(
        self,
        *,
        class_level: int,
        subject: str,
        language: str,
        source_text: str,
        available_pdf_diagrams: list[dict[str, str]] | None = None,
        reference_paper_text: str | None = None,
        repair_errors: list[str] | None = None,
    ) -> SchoolNotesDocument:
        user_prompt = build_school_notes_user_prompt(
            class_level=class_level,
            subject=subject,
            language=language,
            source_text=source_text,
            available_pdf_diagrams=available_pdf_diagrams,
            reference_paper_text=reference_paper_text,
        )
        if repair_errors:
            errors_block = "\n".join(f"- {err}" for err in repair_errors)
            user_prompt += (
                "\n\n<validation_errors_to_fix>\n"
                "Your previous output failed strict validation. Fix ALL of these issues:\n"
                f"{errors_block}\n</validation_errors_to_fix>"
            )

        completion = await self._client.chat.completions.create(
            model=self._model,
            temperature=0.25,
            max_tokens=16384,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "SchoolNotesDocument",
                    "strict": True,
                    "schema": _SCHOOL_NOTES_JSON_SCHEMA,
                },
            },
            messages=[
                {"role": "system", "content": SCHOOL_NOTES_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = completion.choices[0].message.content
        if not content:
            raise ValueError("OpenAI returned an empty response for SchoolNotesDocument.")
        return normalize_and_validate(content, SchoolNotesDocument)

    async def generate_cheat_sheet(
        self,
        *,
        class_band: ClassBand,
        subject: str,
        source_text: str,
        available_pdf_diagrams: list[dict[str, str]] | None = None,
        reference_paper_text: str | None = None,
        repair_errors: list[str] | None = None,
    ) -> CheatSheetDocument:
        user_prompt = build_cheat_sheet_user_prompt(
            class_band=class_band,
            subject=subject,
            source_text=source_text,
            available_pdf_diagrams=available_pdf_diagrams,
            reference_paper_text=reference_paper_text,
        )
        if repair_errors:
            errors_block = "\n".join(f"- {err}" for err in repair_errors)
            user_prompt += (
                "\n\n<validation_errors_to_fix>\n"
                "Your previous output failed strict validation. Fix ALL of these issues:\n"
                f"{errors_block}\n</validation_errors_to_fix>"
            )

        completion = await self._client.chat.completions.create(
            model=self._model,
            temperature=0.2,
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "CheatSheetDocument",
                    "strict": True,
                    "schema": _CHEAT_SHEET_JSON_SCHEMA,
                },
            },
            messages=[
                {"role": "system", "content": CHEATSHEET_9_16_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        content = completion.choices[0].message.content
        if not content:
            raise ValueError("OpenAI returned an empty response for CheatSheetDocument.")
        return normalize_and_validate(content, CheatSheetDocument)

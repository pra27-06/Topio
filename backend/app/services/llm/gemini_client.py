"""Google Gemini (`gemini-2.5-flash`) Structured Outputs Client via `google-genai` SDK."""

from __future__ import annotations

import asyncio
import copy
import json
import logging
import time
from typing import Any, Optional, Type, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.schemas.assignment import AssignmentSolutionDocument
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument, CollegeTopic
from app.schemas.common import ClassBand
from app.schemas.notes import SchoolNotesDocument
from app.services.llm.normalizer import normalize_and_validate
from app.services.llm.prompts.assignment import (
    ASSIGNMENT_SOLUTION_PROMPT,
    build_assignment_user_prompt,
)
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

logger = logging.getLogger(__name__)

_MIN_GEMINI_OUTPUT_TOKENS = 16384
_THINKING_BUDGET_TOKENS = 512
_FALLBACK_GEMINI_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
    "gemini-2.5-flash",
)
_RETIRED_MODEL_MARKERS = ("404", "not_found", "no longer available")
_GEO_BLOCKED_MARKERS = ("location is not supported", "failed_precondition")
_API_KEY_ERROR_MARKERS = (
    "api key",
    "api_key",
    "permission_denied",
    "unauthenticated",
    "consumer",
    "suspended",
    "billing",
)
_GEO_PROXY_ACTIVE = False
_DISCOVERED_LIVE_MODELS: list[str] = []
_DISCOVERED_LIVE_AT: float = 0.0
_TRANSIENT_ERROR_MARKERS = (
    "500",
    "502",
    "503",
    "504",
    "internal",
    "unavailable",
    "overloaded",
    "high demand",
    "429",
    "resource_exhausted",
    "rate limit",
    "timed out",
    "timeout",
    "connecterror",
    "remoteprotocol",
    "readerror",
    "connection",
    "reset",
)
_ALLOWED_GEMINI_SCHEMA_KEYS = {
    "type",
    "description",
    "enum",
    "nullable",
    "items",
    "properties",
    "required",
}


def _resolve_and_clean_schema(node: Any, defs: dict[str, Any]) -> Any:
    """Recursively inline $ref, simplify anyOf nullables, stringify enums, and keep Gemini REST keys."""
    if isinstance(node, list):
        return [_resolve_and_clean_schema(item, defs) for item in node]
    if not isinstance(node, dict):
        return node

    # Resolve $ref inline
    if "$ref" in node:
        ref_path = str(node["$ref"])
        ref_name = ref_path.rsplit("/", 1)[-1]
        target = copy.deepcopy(defs.get(ref_name, {}))
        # Preserve sibling description if present
        if "description" in node and "description" not in target:
            target["description"] = node["description"]
        return _resolve_and_clean_schema(target, defs)

    # Collapse Pydantic Optional[T] -> anyOf: [T, {"type": "null"}]
    if "anyOf" in node and isinstance(node["anyOf"], list):
        branches = node["anyOf"]
        non_null = [b for b in branches if not (isinstance(b, dict) and b.get("type") == "null")]
        has_null = len(non_null) < len(branches)
        if non_null:
            chosen = _resolve_and_clean_schema(copy.deepcopy(non_null[0]), defs)
            if isinstance(chosen, dict):
                if has_null:
                    chosen["nullable"] = True
                if "description" in node and "description" not in chosen:
                    chosen["description"] = node["description"]
            return chosen

    out: dict[str, Any] = {}

    if "const" in node:
        val = str(node["const"])
        out["type"] = "string"
        out["enum"] = [val]
    elif "enum" in node and isinstance(node["enum"], list):
        raw_enum = node["enum"]
        str_values = [str(v) for v in raw_enum]
        out["type"] = "string"
        out["enum"] = str_values
        if any(not isinstance(v, str) for v in raw_enum):
            allowed_note = f"Allowed values: {', '.join(str_values)}."
            existing_desc = str(node.get("description") or "").strip()
            out["description"] = f"{existing_desc} {allowed_note}".strip()
    elif "type" in node:
        out["type"] = node["type"]

    if "description" in node and "description" not in out:
        out["description"] = str(node["description"])

    if "nullable" in node:
        out["nullable"] = bool(node["nullable"])

    if "properties" in node and isinstance(node["properties"], dict):
        out["properties"] = {
            k: _resolve_and_clean_schema(v, defs) for k, v in node["properties"].items()
        }

    if "required" in node and isinstance(node["required"], list):
        # Keep only required keys that exist in properties
        props = out.get("properties", {})
        out["required"] = [r for r in node["required"] if not props or r in props]

    if "items" in node:
        out["items"] = _resolve_and_clean_schema(node["items"], defs)

    return {k: v for k, v in out.items() if k in _ALLOWED_GEMINI_SCHEMA_KEYS}


def _to_gemini_response_schema(model_cls: type[BaseModel]) -> dict[str, Any]:
    """Generate a Gemini REST API-safe JSON Schema (no $defs, $ref, additionalProperties, or int enums)."""
    raw_schema = copy.deepcopy(model_cls.model_json_schema())
    defs = raw_schema.get("$defs", {})
    return _resolve_and_clean_schema(raw_schema, defs)


def _append_repair_feedback(user_prompt: str, repair_errors: list[str] | None, header: str) -> str:
    if not repair_errors:
        return user_prompt
    errors_block = "\n".join(f"- {err}" for err in repair_errors)
    return (
        f"{user_prompt}\n\n<validation_errors_to_fix>\n"
        f"{header}\n{errors_block}\n</validation_errors_to_fix>"
    )


def _build_generation_config(
    *,
    system_instruction: str,
    temperature: float,
    max_output_tokens: int,
    response_schema: Any,
) -> types.GenerateContentConfig:
    kwargs: dict[str, Any] = {
        "system_instruction": system_instruction,
        "temperature": temperature,
        "max_output_tokens": max(max_output_tokens, _MIN_GEMINI_OUTPUT_TOKENS),
        "response_mime_type": "application/json",
        "response_schema": response_schema,
    }
    if hasattr(types, "ThinkingConfig") and "thinking_config" in types.GenerateContentConfig.model_fields:
        try:
            kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=_THINKING_BUDGET_TOKENS)
        except Exception:
            pass
    return types.GenerateContentConfig(**kwargs)


def _without_thinking_config(config: types.GenerateContentConfig) -> types.GenerateContentConfig:
    """Return a copy of `config` without `thinking_config` for fallback models that reject it."""
    if getattr(config, "thinking_config", None) is None:
        return config
    return config.model_copy(update={"thinking_config": None})


def _thinking_config_for_model(
    candidate_model: str,
    config: types.GenerateContentConfig,
) -> types.GenerateContentConfig:
    """Tune thinking & max_output_tokens per model: 65K + MINIMAL for Gemini 3 Flash; <=32K for -lite models."""
    low = (candidate_model or "").lower()
    updates: dict[str, Any] = {}
    if "lite" in low:
        cur_max = getattr(config, "max_output_tokens", None) or 32768
        if cur_max > 32768:
            updates["max_output_tokens"] = 32768
    if hasattr(types, "ThinkingConfig") and "thinking_config" in types.GenerateContentConfig.model_fields:
        if low.startswith("gemini-3-") or low.startswith("gemini-3.1-"):
            try:
                cur_tokens = getattr(config, "max_output_tokens", None) or 0
                level = "LOW" if cur_tokens >= 24576 else "MINIMAL"
                updates["thinking_config"] = types.ThinkingConfig(thinking_level=level)
            except Exception:
                pass
    return config.model_copy(update=updates) if updates else config


class GeminiLLMClient:
    """Async Gemini Structured Outputs client supporting all Topio pipelines."""

    def __init__(
        self,
        client: Optional[genai.Client] = None,
        model: Optional[str] = None,
        max_output_tokens: Optional[int] = None,
        retry_backoff_seconds: float = 0.8,
        request_timeout_seconds: float = 65.0,
    ) -> None:
        settings = get_settings()
        self._model = model or settings.gemini_model
        self._max_output_tokens = max(
            max_output_tokens or settings.gemini_max_output_tokens,
            _MIN_GEMINI_OUTPUT_TOKENS,
        )
        self._retry_backoff_seconds = max(0.0, float(retry_backoff_seconds))
        self._request_timeout_seconds = max(1.0, float(request_timeout_seconds))
        self.last_model_used: str = self._model
        self._custom_client: bool = client is not None
        self._proxy_client: Optional[genai.Client] = None
        proxy_url = (settings.gemini_proxy_url or "").strip().rstrip("/")
        if not proxy_url and settings.frontend_origin.startswith("https://"):
            proxy_url = f"{settings.frontend_origin.rstrip('/')}/api/gemini"
        self._proxy_url: str = proxy_url
        self._api_key: str = settings.gemini_api_key

        if client is not None:
            self._client = client
        else:
            if not settings.gemini_api_key:
                raise RuntimeError("GEMINI_API_KEY is not configured.")
            self._client = genai.Client(
                api_key=settings.gemini_api_key,
                http_options=types.HttpOptions(api_version="v1beta"),
            )

    def _active_client(self) -> genai.Client:
        if not self._custom_client and _GEO_PROXY_ACTIVE and self._proxy_url:
            if self._proxy_client is None:
                self._proxy_client = genai.Client(
                    api_key=self._api_key,
                    http_options=types.HttpOptions(base_url=self._proxy_url, api_version="v1beta"),
                )
            return self._proxy_client
        return self._client

    async def _discover_live_models(self, *, already_tried: set[str]) -> list[str]:
        """Dynamically list active generateContent Flash/Hydrogen models from Gemini v1beta API."""
        global _DISCOVERED_LIVE_MODELS, _DISCOVERED_LIVE_AT
        now = time.monotonic()
        if _DISCOVERED_LIVE_MODELS and (now - _DISCOVERED_LIVE_AT) < 1800.0:
            return [m for m in _DISCOVERED_LIVE_MODELS if m not in already_tried]

        active = self._active_client()
        models_svc = getattr(getattr(active, "aio", None), "models", None)
        list_fn = getattr(models_svc, "list", None)
        if not callable(list_fn):
            return []
        try:
            pager = await asyncio.wait_for(list_fn(), timeout=8.0)
            discovered: list[str] = []
            if hasattr(pager, "__aiter__"):
                async for m in pager:
                    name = str(getattr(m, "name", "") or "").removeprefix("models/").strip()
                    actions = [str(a).lower() for a in (getattr(m, "supported_actions", None) or [])]
                    if not name or (actions and "generatecontent" not in actions):
                        continue
                    low = name.lower()
                    if any(skip in low for skip in ("embedding", "imagen", "veo", "tts", "audio", "robotics", "computer-use")):
                        continue
                    if low.startswith("gemini-"):
                        discovered.append(name)
            else:
                for m in (pager or []):
                    name = str(getattr(m, "name", "") or "").removeprefix("models/").strip()
                    if name.lower().startswith("gemini-"):
                        discovered.append(name)

            # Rank fast Flash-Lite / Flash / Hydrogen models first
            def _rank(m_name: str) -> tuple[int, str]:
                ln = m_name.lower()
                if "flash-lite" in ln:
                    return (0, m_name)
                if "hydrogen" in ln or "flash" in ln:
                    return (1, m_name)
                return (2, m_name)

            discovered = sorted(dict.fromkeys(discovered), key=_rank)
            if discovered:
                _DISCOVERED_LIVE_MODELS = discovered[:8]
                _DISCOVERED_LIVE_AT = now
                logger.info("Discovered live Gemini models: %s", _DISCOVERED_LIVE_MODELS)
                return [m for m in _DISCOVERED_LIVE_MODELS if m not in already_tried]
        except Exception as exc:
            logger.warning("Dynamic Gemini model discovery failed: %s", exc)
        return []

    async def _invoke_model(
        self,
        *,
        candidate_model: str,
        contents: Any,
        config: types.GenerateContentConfig,
    ) -> str:
        global _GEO_PROXY_ACTIVE
        active = self._active_client()
        eff_config = _thinking_config_for_model(candidate_model, config)
        try:
            response = await asyncio.wait_for(
                active.aio.models.generate_content(
                    model=candidate_model,
                    contents=contents,
                    config=eff_config,
                ),
                timeout=self._request_timeout_seconds,
            )
        except Exception as exc:
            msg = str(exc).lower()
            if (
                not self._custom_client
                and not _GEO_PROXY_ACTIVE
                and self._proxy_url
                and any(tok in msg for tok in _GEO_BLOCKED_MARKERS)
            ):
                logger.warning(
                    "Gemini direct location blocked (%s); switching to US relay %s",
                    exc,
                    self._proxy_url,
                )
                _GEO_PROXY_ACTIVE = True
                active = self._active_client()
                return await self._invoke_model(
                    candidate_model=candidate_model,
                    contents=contents,
                    config=config,
                )
            if "400" in msg:
                if any(tok in msg for tok in _API_KEY_ERROR_MARKERS):
                    raise
                last_400: Exception = exc
                if getattr(eff_config, "thinking_config", None) is not None:
                    try:
                        response = await asyncio.wait_for(
                            active.aio.models.generate_content(
                                model=candidate_model,
                                contents=contents,
                                config=_without_thinking_config(eff_config),
                            ),
                            timeout=self._request_timeout_seconds,
                        )
                    except Exception as exc_no_think:
                        last_400 = exc_no_think
                        if "400" not in str(exc_no_think).lower():
                            raise
                        response = None  # type: ignore[assignment]
                else:
                    response = None  # type: ignore[assignment]

                if response is None and getattr(eff_config, "response_schema", None) is not None:
                    logger.warning(
                        "Gemini '%s' rejected structured config with 400 (%s); retrying in JSON-only mode.",
                        candidate_model,
                        last_400,
                    )
                    json_only_cfg = eff_config.model_copy(
                        update={"response_schema": None, "thinking_config": None}
                    )
                    response = await asyncio.wait_for(
                        active.aio.models.generate_content(
                            model=candidate_model,
                            contents=contents,
                            config=json_only_cfg,
                        ),
                        timeout=self._request_timeout_seconds,
                    )
                elif response is None:
                    raise last_400
            else:
                raise

        text = getattr(response, "text", None)
        if not text:
            raise ValueError(f"Gemini model '{candidate_model}' returned an empty response.")
        self.last_model_used = candidate_model
        return text

    async def _call_gemini(
        self,
        *,
        contents: Any,
        config: types.GenerateContentConfig,
    ) -> str:
        candidates = list(dict.fromkeys([self._model, *_FALLBACK_GEMINI_MODELS]))
        transient_candidates: list[str] = []
        last_exc: Exception | None = None

        for candidate_model in candidates:
            try:
                return await self._invoke_model(
                    candidate_model=candidate_model,
                    contents=contents,
                    config=config,
                )
            except Exception as exc:
                last_exc = exc
                msg = str(exc).lower()
                is_retired = any(tok in msg for tok in _RETIRED_MODEL_MARKERS)
                is_key_err = any(tok in msg for tok in _API_KEY_ERROR_MARKERS)
                is_model_bad_req = ("400" in msg or "invalid_argument" in msg) and not is_key_err
                is_transient = isinstance(exc, (asyncio.TimeoutError, TimeoutError, OSError, ConnectionError)) or any(
                    tok in msg for tok in _TRANSIENT_ERROR_MARKERS
                )
                if is_retired or is_model_bad_req:
                    logger.info("Skipping unavailable/retired Gemini model '%s': %s", candidate_model, exc)
                    continue
                if is_transient:
                    logger.warning(
                        "Transient Gemini error on '%s', trying next fallback: %s (%r)",
                        candidate_model,
                        exc,
                        exc,
                    )
                    transient_candidates.append(candidate_model)
                    continue
                raise

        # Quick single retry pass on the top transient candidate when spikes hit models together.
        if transient_candidates:
            for pass_idx, candidate_model in enumerate(transient_candidates[:1]):
                if self._retry_backoff_seconds > 0:
                    await asyncio.sleep(min(2.5, self._retry_backoff_seconds * (2 ** pass_idx)))
                try:
                    return await self._invoke_model(
                        candidate_model=candidate_model,
                        contents=contents,
                        config=config,
                    )
                except Exception as exc:
                    last_exc = exc
                    msg = str(exc).lower()
                    is_transient = isinstance(exc, (asyncio.TimeoutError, TimeoutError)) or any(
                        tok in msg for tok in _TRANSIENT_ERROR_MARKERS
                    )
                    if not is_transient:
                        raise

        # If all static model IDs returned 404/retired, discover live active Flash models via models.list()
        if last_exc is not None and any(tok in str(last_exc).lower() for tok in _RETIRED_MODEL_MARKERS):
            live_candidates = await self._discover_live_models(already_tried=set(candidates))
            for candidate_model in live_candidates[:4]:
                try:
                    return await self._invoke_model(
                        candidate_model=candidate_model,
                        contents=contents,
                        config=config,
                    )
                except Exception as exc:
                    last_exc = exc
                    msg = str(exc).lower()
                    if any(tok in msg for tok in _RETIRED_MODEL_MARKERS) or ("400" in msg and not any(tok in msg for tok in _API_KEY_ERROR_MARKERS)):
                        continue
                    if any(tok in msg for tok in _TRANSIENT_ERROR_MARKERS):
                        continue
                    raise

        if last_exc is not None:
            raise last_exc
        raise ValueError("Gemini returned an empty response.")

    async def _call_and_parse(
        self,
        *,
        contents: Any,
        config: types.GenerateContentConfig,
        model_cls: type[BaseModel],
    ) -> Any:
        """Invoke Gemini across fallback models, auto-repairing truncated JSON or switching model on malformed JSON."""
        candidates = list(dict.fromkeys([self._model, *_FALLBACK_GEMINI_MODELS]))
        last_exc: Exception | None = None
        for idx, candidate_model in enumerate(candidates):
            try:
                raw_text = await self._invoke_model(
                    candidate_model=candidate_model,
                    contents=contents,
                    config=config,
                )
                return normalize_and_validate(raw_text, model_cls)
            except Exception as exc:
                last_exc = exc
                msg = str(exc).lower()
                is_retired = any(tok in msg for tok in _RETIRED_MODEL_MARKERS)
                is_key_err = any(tok in msg for tok in _API_KEY_ERROR_MARKERS)
                is_model_bad_req = ("400" in msg or "invalid_argument" in msg) and not is_key_err
                is_parse_or_schema = (not isinstance(exc, ValidationError)) and (
                    isinstance(exc, (json.JSONDecodeError, ValueError))
                    or any(tok in msg for tok in ("expecting", "empty response"))
                )
                is_transient = isinstance(exc, (asyncio.TimeoutError, TimeoutError, OSError, ConnectionError)) or any(
                    tok in msg for tok in _TRANSIENT_ERROR_MARKERS
                )
                if is_retired or is_parse_or_schema or is_model_bad_req:
                    logger.warning(
                        "Gemini '%s' failed (%s); falling back to next model.",
                        candidate_model,
                        type(exc).__name__,
                    )
                    continue
                if is_transient:
                    if self._retry_backoff_seconds > 0 and idx < len(candidates) - 1:
                        await asyncio.sleep(min(4.0, self._retry_backoff_seconds * (1.5 ** idx)))
                    logger.warning("Transient Gemini error on '%s': %s", candidate_model, exc)
                    continue
                raise

        if last_exc is not None and any(tok in str(last_exc).lower() for tok in _RETIRED_MODEL_MARKERS):
            live_candidates = await self._discover_live_models(already_tried=set(candidates))
            for candidate_model in live_candidates[:4]:
                try:
                    raw_text = await self._invoke_model(
                        candidate_model=candidate_model,
                        contents=contents,
                        config=config,
                    )
                    return normalize_and_validate(raw_text, model_cls)
                except Exception as exc:
                    last_exc = exc
                    msg = str(exc).lower()
                    if (
                        any(tok in msg for tok in _RETIRED_MODEL_MARKERS)
                        or any(tok in msg for tok in _TRANSIENT_ERROR_MARKERS)
                        or (isinstance(exc, (json.JSONDecodeError, ValueError)) and not isinstance(exc, ValidationError))
                        or ("400" in msg and not any(tok in msg for tok in _API_KEY_ERROR_MARKERS))
                    ):
                        continue
                    raise

        if last_exc is not None:
            raise last_exc
        raise ValueError("Gemini returned no usable output.")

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
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed strict validation. Fix ALL of these issues:",
        )

        return await self._call_and_parse(
            contents=user_prompt,
            config=_build_generation_config(
                system_instruction=SCHOOL_NOTES_PROMPT,
                temperature=0.25,
                max_output_tokens=self._max_output_tokens,
                response_schema=_to_gemini_response_schema(SchoolNotesDocument),
            ),
            model_cls=SchoolNotesDocument,
        )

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
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed strict validation. Fix ALL of these issues:",
        )

        return await self._call_and_parse(
            contents=user_prompt,
            config=_build_generation_config(
                system_instruction=CHEATSHEET_9_16_PROMPT,
                temperature=0.2,
                max_output_tokens=self._max_output_tokens,
                response_schema=_to_gemini_response_schema(CheatSheetDocument),
            ),
            model_cls=CheatSheetDocument,
        )

    async def generate_cbse_paper(
        self,
        *,
        class_level: str,
        subject: str,
        total_marks: int,
        difficulty: str,
        chapters: list[dict[str, str]],
        edudel_exemplars: str | None = None,
        map_chapters: list[str] | None = None,
        repair_errors: list[str] | None = None,
    ) -> CbseQuestionPaperDocument:
        user_prompt = build_cbse_user_prompt(
            class_level=class_level,
            subject=subject,
            total_marks=total_marks,
            difficulty=difficulty,
            chapters=chapters,
            edudel_exemplars=edudel_exemplars,
            map_chapters=map_chapters,
        )
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed CBSE blueprint/arithmetic validation. Fix ALL of these:",
        )

        return await self._call_and_parse(
            contents=user_prompt,
            config=_build_generation_config(
                system_instruction=CBSE_PAPER_PROMPT,
                temperature=0.35,
                max_output_tokens=self._max_output_tokens,
                response_schema=CBSE_PAPER_RESPONSE_SCHEMA,
            ),
            model_cls=CbseQuestionPaperDocument,
        )

    async def generate_college_notes(
        self,
        *,
        syllabus_or_chapter_text: str,
        language_mode: str = "Formal English",
        subject_name: str | None = None,
        available_pdf_diagrams: list[dict[str, str]] | None = None,
        reference_paper_text: str | None = None,
        repair_errors: list[str] | None = None,
    ) -> CollegeNotesDocument:
        user_prompt = build_college_user_prompt(
            syllabus_or_chapter_text=syllabus_or_chapter_text,
            language_mode=language_mode,
            subject_name=subject_name,
            available_pdf_diagrams=available_pdf_diagrams,
            reference_paper_text=reference_paper_text,
        )
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed strict validation. Fix ALL of these issues:",
        )

        return await self._call_and_parse(
            contents=user_prompt,
            config=_build_generation_config(
                system_instruction=COLLEGE_NOTES_PROMPT,
                temperature=0.2,
                max_output_tokens=max(self._max_output_tokens, 28672),
                response_schema=COLLEGE_NOTES_RESPONSE_SCHEMA,
            ),
            model_cls=CollegeNotesDocument,
        )

    async def enrich_college_topic(
        self,
        *,
        topic: CollegeTopic,
        validation_errors: list[str],
        subject_name: str | None,
        language_mode: str,
        syllabus_or_chapter_text: str,
        reference_paper_text: str | None = None,
    ) -> CollegeTopic:
        """Deepen and repair one weak CollegeTopic in isolation with full token focus."""
        import json as _json

        topic_schema = copy.deepcopy(COLLEGE_NOTES_RESPONSE_SCHEMA["properties"]["topics"]["items"])
        errors_txt = "\n".join(f"- {err}" for err in validation_errors)
        ref_block = (
            f"\n<pyq_reference>\n{reference_paper_text[:5000]}\n</pyq_reference>"
            if reference_paper_text
            else ""
        )
        prompt = (
            f"<subject>{subject_name or 'Engineering / University Course'}</subject>\n"
            f"<language_mode>{language_mode}</language_mode>\n"
            f"<topic_to_upgrade>\n{_json.dumps(topic.model_dump(), ensure_ascii=False)}\n</topic_to_upgrade>\n"
            f"<defects_to_fix>\n{errors_txt}\n</defects_to_fix>\n"
            f"<syllabus_context>\n{syllabus_or_chapter_text[:10000]}\n</syllabus_context>"
            f"{ref_block}\n"
            "Rewrite ONLY this single CollegeTopic object at 10/10 exam mastery depth. "
            "Fix every listed defect: write COMPLETE runnable code with ZERO placeholders/TODOs/stubs "
            "covering EVERY algorithm named in this topic, include >= 6 line_by_line_explanation items per code, "
            "full pass-by-pass dry_run_trace with real numbers, complete step-by-step derivations & solved_numericals "
            "covering collisions/formulas/edge cases, >= 3 detailed_theory_sections, and Basic/Medium/Hard Q&As."
        )
        return await self._call_and_parse(
            contents=prompt,
            config=_build_generation_config(
                system_instruction=COLLEGE_NOTES_PROMPT,
                temperature=0.15,
                max_output_tokens=min(self._max_output_tokens, 32768),
                response_schema=topic_schema,
            ),
            model_cls=CollegeTopic,
        )

    async def generate_college_topic_group(
        self,
        *,
        topic_id: str,
        missing_subtopics: list[str],
        subject_name: str | None,
        language_mode: str,
        full_syllabus_text: str,
        reference_paper_text: str | None = None,
    ) -> CollegeTopic:
        """Generate one full-depth CollegeTopic covering specific omitted syllabus subtopics."""
        topic_schema = copy.deepcopy(COLLEGE_NOTES_RESPONSE_SCHEMA["properties"]["topics"]["items"])
        sub_list = "\n".join(f"- {sub}" for sub in missing_subtopics)
        ref_block = (
            f"\n<matching_unit_pyq_reference>\n{reference_paper_text[:5000]}\n</matching_unit_pyq_reference>"
            if reference_paper_text
            else ""
        )
        prompt = (
            f"<subject>{subject_name or 'Engineering / University Course'}</subject>\n"
            f"<language_mode>{language_mode}</language_mode>\n"
            f"<assigned_topic_id>{topic_id}</assigned_topic_id>\n"
            f"<subtopics_to_teach_completely>\n{sub_list}\n</subtopics_to_teach_completely>\n"
            f"<syllabus_context>\n{full_syllabus_text[:8000]}\n</syllabus_context>"
            f"{ref_block}\n"
            "Generate ONE comprehensive, exam-mastery CollegeTopic JSON object teaching ALL listed "
            "<subtopics_to_teach_completely> thoroughly from zero to university exam 10/10 depth. "
            "Cover EVERY named method/theorem explicitly — never skip any item in the list! "
            "Include: clear zero_to_hero_intuition, textbook_definition, key_terms_glossary, "
            ">= 3 point-wise detailed_theory_sections (covering every listed subtopic), "
            "step-by-step derivations (e.g. convergence order/error bounds), complete step-by-step "
            "solved_numericals with real iteration tables, COMPLETE compilable C++ code_examples "
            "for EVERY method/algorithm where implementation applies (with >= 6 line_by_line_explanation "
            "items and numerical dry_run_trace), interactive visual_graphs where helpful, "
            "Basic + Medium + Hard practice_questions (solving matching PYQ questions when present), "
            "quick_recall, and 3 crisp Simple-English ppt_slides. Strictly stay within these syllabus subtopics."
        )
        return await self._call_and_parse(
            contents=prompt,
            config=_build_generation_config(
                system_instruction=COLLEGE_NOTES_PROMPT,
                temperature=0.2,
                max_output_tokens=min(max(self._max_output_tokens, 16384), 32768),
                response_schema=topic_schema,
            ),
            model_cls=CollegeTopic,
        )

    async def generate_assignment_solutions(
        self,
        *,
        subject: str,
        language: str,
        assignment_text: str,
        repair_errors: list[str] | None = None,
    ) -> AssignmentSolutionDocument:
        user_prompt = build_assignment_user_prompt(
            subject=subject,
            language=language,
            assignment_text=assignment_text,
        )
        user_prompt = _append_repair_feedback(
            user_prompt,
            repair_errors,
            "Your previous output failed strict validation. Fix ALL of these issues:",
        )

        return await self._call_and_parse(
            contents=user_prompt,
            config=_build_generation_config(
                system_instruction=ASSIGNMENT_SOLUTION_PROMPT,
                temperature=0.2,
                max_output_tokens=self._max_output_tokens,
                response_schema=_to_gemini_response_schema(AssignmentSolutionDocument),
            ),
            model_cls=AssignmentSolutionDocument,
        )

    async def extract_syllabus_from_image(
        self,
        *,
        image_bytes: bytes,
        mime_type: str,
        filename: str,
    ) -> tuple[str, str]:
        """OCR / extract structured syllabus topics and unit title from an uploaded image."""
        import json as _json

        schema = {
            "type": "object",
            "required": ["title", "syllabus_text"],
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Concise subject or unit/module title visible in the syllabus image, or empty string.",
                },
                "syllabus_text": {
                    "type": "string",
                    "description": "Clean line-by-line transcription of all units, topics, subtopics, and marks visible in the image.",
                },
            },
        }
        prompt = (
            f"Read this uploaded syllabus or topic photo ({filename}). "
            "Transcribe ALL visible units, module headings, topics, subtopics, and mark weights accurately in clean Markdown/plain text. "
            "Preserve unit numbering (e.g. Unit I, Unit II). Do NOT invent topics not visible in the image."
        )
        raw_text = await self._call_gemini(
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
                prompt,
            ],
            config=_build_generation_config(
                system_instruction="You are an accurate academic OCR transcriber. Extract the exact syllabus content as JSON.",
                temperature=0.1,
                max_output_tokens=4096,
                response_schema=schema,
            ),
        )
        parsed = _json.loads(raw_text)
        return str(parsed.get("title") or "").strip(), str(parsed.get("syllabus_text") or "").strip()

    async def extract_document_batch_from_images(
        self,
        *,
        page_images: list[tuple[int, bytes, str]],
        source_name: str,
        mode_hint: str = "exam_or_notes",
    ) -> tuple[str, dict[int, str]]:
        """Batch-OCR 1..N scanned PDF/photo pages in one Gemini Vision JSON call."""
        import json as _json

        if not page_images:
            return "", {}

        schema = {
            "type": "object",
            "required": ["title", "pages"],
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Concise document/paper/subject title detected across these pages, or empty string.",
                },
                "pages": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["page_number", "text"],
                        "properties": {
                            "page_number": {"type": "integer"},
                            "text": {
                                "type": "string",
                                "description": (
                                    "Complete faithful Markdown + KaTeX transcription of every question, "
                                    "sub-part, equation, matrix, table, diagram/figure label, and mark weight."
                                ),
                            },
                        },
                    },
                },
            },
        }
        page_nums_str = ", ".join(str(p[0]) for p in page_images)
        contents: list[Any] = []
        for page_num, img_bytes, mime_type in page_images:
            contents.append(f"[Page {page_num}]")
            contents.append(types.Part.from_bytes(data=img_bytes, mime_type=mime_type))

        contents.append(
            f"Transcribe pages [{page_nums_str}] of '{source_name}' (document type: {mode_hint}).\n"
            "STRICT OCR RULES:\n"
            "1. Read every page in full, including tilted/camera-photographed booklets, faded ink, subscripts/superscripts, and margin mark tags like [2.5], (5), [10].\n"
            "2. Preserve exact question numbers and sub-parts (e.g., Q1(a), Q4(b), OR choices, Unit headers).\n"
            "3. Render ALL mathematical expressions, integrals, derivatives, fractions, ODEs/PDEs, piecewise functions (\\\\begin{cases}...\\\\end{cases}), and matrices/vectors (\\\\begin{bmatrix}...\\\\end{bmatrix}) using valid LaTeX ($...$ or $$...$$).\n"
            "4. Render numeric/data tables using standard GitHub Markdown pipe tables.\n"
            "5. If a handwritten/printed figure or graph appears, briefly describe key labeled values in [Figure: ...]. Ignore irrelevant stray pencil scribbles/doodles or desk edges.\n"
            "6. Return exact matching page_number integers for every provided page."
        )
        raw_text = await self._call_gemini(
            contents=contents,
            config=_build_generation_config(
                system_instruction=(
                    "You are a precision academic OCR transcriber for STEM/humanities exam papers, notes, and syllabi. "
                    "Extract exact verbatim questions, math equations in LaTeX, tables, and mark schemes as JSON."
                ),
                temperature=0.1,
                max_output_tokens=12288,
                response_schema=schema,
            ),
        )
        parsed = _json.loads(raw_text)
        title = str(parsed.get("title") or "").strip()
        page_texts: dict[int, str] = {}
        for item in parsed.get("pages") or []:
            if not isinstance(item, dict):
                continue
            try:
                pno = int(item.get("page_number"))
            except (TypeError, ValueError):
                continue
            txt = str(item.get("text") or "").strip()
            if txt:
                page_texts[pno] = txt
        return title, page_texts

    async def answer_doubt_chat(
        self,
        *,
        system_instruction: str,
        prompt_text: str,
        image_bytes: bytes | None = None,
        image_mime_type: str | None = None,
    ) -> tuple[str, str]:
        """Generate a fast, ChatGPT-quality markdown + KaTeX tutor reply for a student/teacher doubt."""
        kwargs: dict[str, Any] = {
            "system_instruction": system_instruction,
            "temperature": 0.35,
            "max_output_tokens": 4096,
        }
        if hasattr(types, "ThinkingConfig") and "thinking_config" in types.GenerateContentConfig.model_fields:
            try:
                kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=_THINKING_BUDGET_TOKENS)
            except Exception:
                pass
        config = types.GenerateContentConfig(**kwargs)

        contents: Any = (
            [
                types.Part.from_bytes(data=image_bytes, mime_type=image_mime_type),
                prompt_text,
            ]
            if image_bytes and image_mime_type
            else prompt_text
        )
        reply = await self._call_gemini(contents=contents, config=config)
        return reply.strip(), self.last_model_used

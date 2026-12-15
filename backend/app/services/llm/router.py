"""Multi-Model LLM Router (Hybrid OpenAI + Gemini with Automatic Gemini Fallback).

- Default `LLM_PROVIDER_MODE == "hybrid"`:
    * When a valid `OPENAI_API_KEY` is configured, `school_notes` & `cheat_sheet`
      route to OpenAI (`gpt-4o-mini`), while `cbse_paper` & `college_notes` route
      to Google Gemini (`gemini-2.5-flash`).
    * If `OPENAI_API_KEY` is empty/placeholder OR if OpenAI raises an auth/quota
      error (`401` / `429` / `insufficient_quota`), the router automatically falls
      back to `GeminiLLMClient` (`gemini-2.5-flash`).
- When `LLM_PROVIDER_MODE == "gemini_only"`:
    * All 4 pipelines route directly to `GeminiLLMClient` (`gemini-2.5-flash`).
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Optional

import openai
from pydantic import ValidationError

from app.core.config import Settings, get_settings
from app.schemas.common import ClassBand, LLMModelName, OutputKind
from app.schemas.envelope import DocumentUnion
from app.services.edudel_service import fetch_edudel_pattern_context
from app.services.pyq_dataset_service import fetch_dataset_pyq_exemplars
from app.services.llm.gemini_client import GeminiLLMClient
from app.services.llm.openai_client import OpenAILLMClient
from app.services.llm.syllabus_scope import (
    extract_clean_syllabus_text,
    filter_pyq_questions_for_syllabus,
    filter_raw_pyq_text_for_syllabus,
    find_missing_syllabus_subtopics,
    prune_off_syllabus_college_sections,
)
from app.services.llm.validators import (
    find_sparse_college_topics,
    validate_assignment_solutions,
    validate_cbse_paper_blueprint,
    validate_cheat_sheet,
    validate_college_notes,
    validate_school_notes,
)

logger = logging.getLogger(__name__)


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
    reference_paper_text: Optional[str] = None
    map_chapters: list[str] | None = None
    extracted_questions: list[dict[str, Any]] = field(default_factory=list)


def _format_verified_questions_block(
    questions: list[dict[str, Any]],
    *,
    scoped_unit_only: bool = False,
) -> str:
    """Build deterministic Q1..Qn coverage block so Notes / Cheat Sheets / Papers cover matching questions."""
    if not questions:
        return ""
    header_tag = "matching_unit_pyq_questions" if scoped_unit_only else "verified_exam_questions_sequential"
    instruction = (
        "MANDATORY INSTRUCTION: These PYQ questions from the student's uploaded exam paper match the student's entered syllabus/unit. "
        "Solve EVERY SINGLE ONE of these matching questions step-by-step inside the corresponding syllabus topic's solved_numericals / derivations / practice_questions (with diagram_id if present). "
        "Do NOT add questions or topics from OTHER units/chapters outside <source_pdf_text>!"
        if scoped_unit_only
        else "MANDATORY INSTRUCTION: Cover and solve EVERY SINGLE ONE of these verified exam questions in exact sequential order "
        "(Q1 to QN — including every sub-part like (a), (b), (c)). Include step-by-step solutions, tree/graph traces, C/C++ algorithms, "
        "marking breakdown, and underlying theory. Attach referenced diagram_id crops via `diagram.pdf_diagram_id`. NEVER skip any sub-question!"
    )
    lines = [
        f'<{header_tag} total="{len(questions)}">',
        instruction,
    ]
    for q in questions:
        qno = q.get("question_number", "")
        unit = q.get("unit", "")
        marks = q.get("marks", "")
        tag = q.get("topic_tag", "")
        text = q.get("question_text", "")
        diag = q.get("diagram_id")
        diag_tag = f' diagram_id="{diag}"' if diag else ""
        lines.append(f'  <q id="{qno}" unit="{unit}" marks="{marks}" topic="{tag}"{diag_tag}>{text}</q>')
    lines.append(f"</{header_tag}>")
    return "\n".join(lines)


def _has_explicit_syllabus_boundary(req: RouterRequest) -> bool:
    """Return True when the student provided a specific unit/chapter syllabus alongside optional PYQs."""
    if req.output_kind == OutputKind.CBSE_PAPER:
        return False
    combined = (req.combined_text or "").strip()
    ref = (req.reference_paper_text or "").strip()
    if "=== WRITTEN SYLLABUS" in combined:
        return True
    if ref and combined and combined != ref:
        return True
    if req.chapters and combined and not combined.lstrip().startswith(("=== VERIFIED", "END TERM EXAMINATION")):
        # Treat chapter PDFs or catalog unit selections accompanied by PYQ uploads as scoped syllabi
        if req.extracted_questions or ref:
            return True
        if len(combined) <= 4500:
            return True
    return False


def is_usable_openai_key(api_key: str) -> bool:
    """Return True only when `api_key` is non-empty and not an example placeholder."""
    key = (api_key or "").strip()
    if not key or len(key) < 12:
        return False
    lower = key.lower()
    if key in ("sk-...", "sk-xxxx") or lower.startswith(("your-", "placeholder", "sk-placeholder")):
        return False
    return True


def _is_openai_fallback_error(exc: Exception) -> bool:
    """Detect OpenAI auth, billing/quota, or rate-limit errors warranting Gemini fallback."""
    if isinstance(
        exc,
        (
            openai.AuthenticationError,
            openai.PermissionDeniedError,
            openai.RateLimitError,
            openai.APIConnectionError,
        ),
    ):
        return True
    if isinstance(exc, openai.APIStatusError) and exc.status_code in (401, 403, 429):
        return True
    msg = str(exc).lower()
    return any(
        token in msg
        for token in ("401", "429", "insufficient_quota", "invalid_api_key", "rate limit", "quota")
    )


def _gemini_enum_for_settings(cfg: Settings) -> LLMModelName:
    raw = (cfg.gemini_model or "").strip()
    try:
        return LLMModelName(raw)
    except ValueError:
        return LLMModelName.GEMINI_3_5_FLASH_LITE


def select_model(output_kind: OutputKind, settings: Optional[Settings] = None) -> LLMModelName:
    cfg = settings or get_settings()
    gemini_model = _gemini_enum_for_settings(cfg)
    if output_kind in (
        OutputKind.CBSE_PAPER,
        OutputKind.COLLEGE_NOTES,
        OutputKind.ASSIGNMENT_SOLUTIONS,
    ):
        return gemini_model

    if output_kind in (OutputKind.SCHOOL_NOTES, OutputKind.CHEAT_SHEET):
        use_openai = cfg.llm_provider_mode == "hybrid" and is_usable_openai_key(cfg.openai_api_key)
        return LLMModelName.GPT_4O_MINI if use_openai else gemini_model

    raise ValueError(f"Unsupported output_kind: {output_kind}")


class LLMRouter:
    """Orchestrates Hybrid / Gemini generation with validation, repair retry, and auto-fallback."""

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
        scoped_syllabus = _has_explicit_syllabus_boundary(req)
        syllabus_scope_text = (
            extract_clean_syllabus_text(req.combined_text) if scoped_syllabus else ""
        )
        matched_questions: list[dict[str, Any]] = []

        if scoped_syllabus and syllabus_scope_text:
            effective_combined_text = req.combined_text
            if req.extracted_questions:
                matched_questions, skipped_questions = filter_pyq_questions_for_syllabus(
                    req.extracted_questions,
                    syllabus_scope_text,
                    req.subject,
                )
                if matched_questions:
                    effective_ref_text = _format_verified_questions_block(
                        matched_questions, scoped_unit_only=True
                    )
                else:
                    filtered_raw = filter_raw_pyq_text_for_syllabus(
                        req.reference_paper_text or "", syllabus_scope_text
                    )
                    effective_ref_text = filtered_raw or (
                        "Uploaded PYQ contained questions from other units "
                        f"({len(skipped_questions)} skipped). Match university exam difficulty/rigor "
                        "while teaching ONLY topics explicitly listed in <source_pdf_text>."
                    )
            elif req.reference_paper_text:
                filtered_raw = filter_raw_pyq_text_for_syllabus(
                    req.reference_paper_text, syllabus_scope_text
                )
                effective_ref_text = filtered_raw or (
                    "Match the university exam difficulty & rigor from the uploaded PYQ while "
                    "teaching ONLY topics explicitly listed in <source_pdf_text>."
                )
            else:
                effective_ref_text = req.reference_paper_text
        else:
            q_seq_block = _format_verified_questions_block(req.extracted_questions)
            effective_combined_text = (
                f"{req.combined_text}\n\n{q_seq_block}".strip()
                if q_seq_block
                else req.combined_text
            )
            effective_ref_text = (
                f"{q_seq_block}\n\n{req.reference_paper_text or ''}".strip()
                if q_seq_block
                else req.reference_paper_text
            )

        if kind == OutputKind.SCHOOL_NOTES:
            if req.class_level is None:
                raise ValueError("class_level (6-12) is required for school_notes.")
            chapter_names = [ch.get("name", "") for ch in req.chapters if ch.get("name")]
            dataset_pyq_context = fetch_dataset_pyq_exemplars(
                class_level=req.class_level,
                subject=req.subject,
                chapter_names=chapter_names,
                difficulty=req.difficulty,
            )
            notes_reference_context = "\n\n".join(
                part
                for part in (
                    dataset_pyq_context or None,
                    effective_ref_text,
                )
                if part
            ) or None
            client = (
                self._get_openai()
                if model_used == LLMModelName.GPT_4O_MINI
                else self._get_gemini()
            )
            doc = await client.generate_school_notes(
                class_level=req.class_level,
                subject=req.subject,
                language=req.language,
                source_text=effective_combined_text,
                available_pdf_diagrams=req.available_pdf_diagrams,
                reference_paper_text=notes_reference_context,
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
                source_text=effective_combined_text,
                available_pdf_diagrams=req.available_pdf_diagrams,
                reference_paper_text=effective_ref_text,
                repair_errors=repair_errors,
            )
            return doc, validate_cheat_sheet(doc)

        if kind == OutputKind.CBSE_PAPER:
            effective_class_level = (
                f"Class {req.class_level}"
                if req.class_level is not None
                else "College / University (UG)"
            )
            chapter_names = [ch.get("name", "") for ch in req.chapters if ch.get("name")]
            base_exemplars = (
                fetch_edudel_pattern_context(
                    class_level=req.class_level,
                    subject=req.subject,
                    difficulty=req.difficulty,
                )
                if req.class_level is not None
                else None
            )
            dataset_exemplars = (
                fetch_dataset_pyq_exemplars(
                    class_level=req.class_level,
                    subject=req.subject,
                    chapter_names=chapter_names,
                    difficulty=req.difficulty,
                )
                if req.class_level is not None
                else None
            )
            combined_exemplars = "\n\n".join(
                part
                for part in (
                    base_exemplars,
                    dataset_exemplars or None,
                    (
                        f"Uploaded Reference / Extracted Exam Questions (cover every question sequentially with exact rigor):\n{effective_ref_text}"
                        if effective_ref_text
                        else None
                    ),
                )
                if part
            ) or None
            doc = await self._get_gemini().generate_cbse_paper(
                class_level=effective_class_level,
                subject=req.subject,
                total_marks=req.total_marks,
                difficulty=req.difficulty,
                chapters=req.chapters,
                edudel_exemplars=combined_exemplars,
                map_chapters=req.map_chapters,
                repair_errors=repair_errors,
            )
            return doc, validate_cbse_paper_blueprint(doc, expected_total_marks=req.total_marks)

        if kind == OutputKind.COLLEGE_NOTES:
            from app.schemas.college_notes import SyllabusCheckItem

            gemini = self._get_gemini()
            doc = await gemini.generate_college_notes(
                syllabus_or_chapter_text=effective_combined_text,
                language_mode=req.language,
                subject_name=req.subject,
                available_pdf_diagrams=req.available_pdf_diagrams,
                reference_paper_text=effective_ref_text,
                repair_errors=repair_errors,
            )

            # 1. Strip any leaked off-syllabus chapters/formulas/exam Qs when an explicit unit/syllabus boundary was provided
            if syllabus_scope_text:
                prune_off_syllabus_college_sections(doc, syllabus_scope_text)

            # 2. Generate any omitted requested syllabus subtopics in parallel so ZERO methods get skipped
            if syllabus_scope_text and repair_errors is None and hasattr(gemini, "generate_college_topic_group"):
                missing_subs = find_missing_syllabus_subtopics(doc, syllabus_scope_text)
                if missing_subs:
                    chunks = [
                        missing_subs[i : i + 3]
                        for i in range(0, min(len(missing_subs), 12), 3)
                    ]
                    logger.info(
                        "Generating %d missing syllabus subtopic group(s) in parallel for %s: %s",
                        len(chunks),
                        req.subject,
                        missing_subs,
                    )
                    start_idx = len(doc.topics) + 1
                    try:
                        extra_topics = await asyncio.wait_for(
                            asyncio.gather(
                                *(
                                    gemini.generate_college_topic_group(
                                        topic_id=f"TOP-{start_idx + offset:02d}",
                                        missing_subtopics=chunk,
                                        subject_name=req.subject,
                                        language_mode=req.language,
                                        full_syllabus_text=syllabus_scope_text,
                                        reference_paper_text=effective_ref_text,
                                    )
                                    for offset, chunk in enumerate(chunks)
                                ),
                                return_exceptions=True,
                            ),
                            timeout=45.0,
                        )
                        for chunk, res in zip(chunks, extra_topics):
                            if isinstance(res, Exception):
                                logger.warning("Missing subtopic group generation failed (%s): %s", chunk, res)
                            else:
                                res.topic_id = f"TOP-{len(doc.topics) + 1:02d}"
                                doc.topics.append(res)
                                for sub_label in chunk:
                                    doc.syllabus_check_sheet.append(
                                        SyllabusCheckItem(
                                            item_id=f"CHK-{len(doc.syllabus_check_sheet) + 1:02d}",
                                            topic_name=res.topic_title[:80],
                                            subtopic_name=sub_label[:120],
                                            scope_size="normal",
                                            exam_priority="High",
                                            checked=False,
                                        )
                                    )
                    except Exception as gap_exc:
                        logger.warning("Parallel missing-subtopic generation timed out/skipped: %s", gap_exc)

            sparse = find_sparse_college_topics(doc)
            if sparse and repair_errors is None and hasattr(gemini, "enrich_college_topic"):
                indices = list(sparse.keys())[:2]
                logger.info(
                    "Enriching %d sparse CollegeTopic section(s) in parallel for %s",
                    len(indices),
                    req.subject,
                )
                try:
                    enriched_results = await asyncio.wait_for(
                        asyncio.gather(
                            *(
                                gemini.enrich_college_topic(
                                    topic=doc.topics[idx],
                                    validation_errors=sparse[idx],
                                    subject_name=req.subject,
                                    language_mode=req.language,
                                    syllabus_or_chapter_text=effective_combined_text,
                                    reference_paper_text=effective_ref_text,
                                )
                                for idx in indices
                            ),
                            return_exceptions=True,
                        ),
                        timeout=30.0,
                    )
                    for idx, res in zip(indices, enriched_results):
                        if isinstance(res, Exception):
                            logger.warning("Topic %d parallel enrichment failed: %s", idx, res)
                        else:
                            doc.topics[idx] = res
                except Exception as enrich_exc:
                    logger.warning("Parallel CollegeTopic enrichment timed out/skipped: %s", enrich_exc)
            return doc, validate_college_notes(doc, source_syllabus_text=syllabus_scope_text or None)

        if kind == OutputKind.ASSIGNMENT_SOLUTIONS:
            doc = await self._get_gemini().generate_assignment_solutions(
                subject=req.subject,
                language=req.language,
                assignment_text=effective_combined_text,
                repair_errors=repair_errors,
            )
            return doc, validate_assignment_solutions(doc)

        raise ValueError(f"Unsupported output_kind: {kind}")

    async def generate(self, req: RouterRequest) -> tuple[DocumentUnion, LLMModelName]:
        model_used = select_model(req.output_kind, self._settings)
        last_errors: list[str] = []
        last_validation_exc: Optional[ValidationError] = None
        last_valid_doc: Optional[DocumentUnion] = None

        for attempt in range(2):  # Initial attempt + at most 1 targeted repair retry
            repair = last_errors if attempt == 1 else None
            try:
                doc, errors = await self._invoke_once(
                    req,
                    model_used=model_used,
                    repair_errors=repair,
                )
                last_valid_doc = doc
                if not errors:
                    return self._postprocess_document(doc, req), model_used
                if (
                    attempt == 1
                    and req.output_kind != OutputKind.CBSE_PAPER
                    and not any("placeholder" in e.lower() for e in errors)
                ):
                    logger.warning(
                        "Returning repaired %s with non-blocking warnings: %s",
                        req.output_kind.value,
                        errors[:3],
                    )
                    return self._postprocess_document(doc, req), model_used
                last_errors = errors
                last_validation_exc = None
            except ValidationError as exc:
                last_validation_exc = exc
                last_errors = [f"Schema validation error: {exc}"]
                logger.warning(
                    "Attempt %d schema validation failed for %s: %s",
                    attempt + 1,
                    req.output_kind.value,
                    exc,
                )
            except json.JSONDecodeError as exc:
                last_validation_exc = None
                last_errors = [
                    f"Malformed or truncated JSON ({exc}). Ensure complete valid JSON within token limits."
                ]
                logger.warning(
                    "Attempt %d JSON decode failed for %s: %s",
                    attempt + 1,
                    req.output_kind.value,
                    exc,
                )
            except ValueError as exc:
                if "is required for" in str(exc) or "Unsupported" in str(exc):
                    raise
                last_validation_exc = None
                last_errors = [str(exc)]
            except Exception as exc:
                if model_used == LLMModelName.GPT_4O_MINI and _is_openai_fallback_error(exc):
                    logger.warning(
                        "OpenAI failed (%s); automatically falling back to Gemini.",
                        exc,
                    )
                    model_used = _gemini_enum_for_settings(self._settings)
                    doc, errors = await self._invoke_once(
                        req,
                        model_used=model_used,
                        repair_errors=None,
                    )
                    last_valid_doc = doc
                    if not errors:
                        return self._postprocess_document(doc, req), model_used
                    last_errors = errors
                else:
                    raise

        if (
            last_valid_doc is not None
            and req.output_kind != OutputKind.CBSE_PAPER
            and not any("placeholder" in e.lower() for e in last_errors)
        ):
            logger.warning(
                "Repair retry errored for %s; falling back to first valid document (%s).",
                req.output_kind.value,
                last_errors[:2],
            )
            return self._postprocess_document(last_valid_doc, req), model_used

        if last_validation_exc is not None:
            logger.error(
                "Validation failed after repair retry for %s:\n%s",
                req.output_kind.value,
                last_validation_exc,
            )
        else:
            logger.error(
                "Validation failed after repair retry for %s: %s",
                req.output_kind.value,
                last_errors,
            )

        concise_reason = "; ".join(last_errors)[:400] if last_errors else "unknown validation error"
        raise LLMGenerationError(
            f"Generation failed validation after repair retry for {req.output_kind.value}: {concise_reason}",
            errors=last_errors,
        )

    @staticmethod
    def _postprocess_document(doc: DocumentUnion, req: RouterRequest) -> DocumentUnion:
        """Run deterministic C++/math verification & LaTeX/Hinglish sanitization."""
        from app.services.llm.text_sanitizer import sanitize_document_text

        if req.output_kind == OutputKind.COLLEGE_NOTES:
            from app.services.verification.code_runner import verify_and_fix_college_document

            verify_and_fix_college_document(doc)

        return sanitize_document_text(doc, language_mode=req.language)

"""Orchestration endpoint: auth -> request_hash -> cache -> quota -> LLM router -> diagram resolver -> render -> store."""

from __future__ import annotations

import asyncio
import logging
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Optional, Type

from fastapi import APIRouter, Depends, HTTPException, status

logger = logging.getLogger(__name__)

from app.core.auth import AuthenticatedUser, get_current_user
from app.core.hashing import compute_request_hash
from app.schemas.assignment import AssignmentSolutionDocument
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import (
    BrandingConfig,
    ClassBand,
    DiagramAsset,
    GenerationMode,
    LLMModelName,
    OutputKind,
    OutputLanguage,
)
from app.schemas.envelope import DocumentUnion, GenerationMeta, TopioRenderPayload
from app.schemas.generation import (
    ExportUrls,
    GenerateJobStartResponse,
    GenerateJobStatusResponse,
    GenerateRequest,
    GenerateResponse,
)
from app.schemas.notes import SchoolNotesDocument
from app.services.cache_and_quota.cache_service import CacheService
from app.services.cache_and_quota.quota_service import QuotaService
from app.services.llm.router import LLMGenerationError, LLMRouter, RouterRequest
from app.services.pdf_ingest.diagram_resolver import resolve_diagrams
from app.services.renderers.export_service import ExportService

router = APIRouter(tags=["Generation"])

_WEB_DIAGRAM_ROOT = Path(tempfile.gettempdir()) / "topio_ingest" / "web_diagrams"
_GEN_JOBS: dict[str, dict[str, Any]] = {}
_BG_TASKS: set[asyncio.Task[Any]] = set()
_JOB_TTL_SECONDS = 90.0


def _prune_old_jobs() -> None:
    now = time.monotonic()
    stale = [jid for jid, job in _GEN_JOBS.items() if now - float(job.get("created_at", now)) > _JOB_TTL_SECONDS]
    for jid in stale:
        _GEN_JOBS.pop(jid, None)


def _friendly_generation_error(exc: Exception) -> tuple[int, str]:
    """Convert raw provider/validation exceptions into crisp, retryable user messages."""
    if isinstance(exc, HTTPException):
        raw = exc.detail
        if isinstance(raw, dict):
            detail = str(raw.get("message") or raw.get("detail") or "Generation hit a temporary formatting issue. Please click Generate again.")
        elif isinstance(raw, str):
            detail = raw
        else:
            detail = "Generation hit a temporary formatting issue. Please click Generate again."
        return exc.status_code, detail
    if isinstance(exc, LLMGenerationError):
        raw_hint = (exc.errors[0] if exc.errors else str(exc)).split("For further information")[0].replace("\n", " ").strip()
        safe_hint = f" ({raw_hint[:120]})" if raw_hint and "http" not in raw_hint.lower() else ""
        return (
            status.HTTP_502_BAD_GATEWAY,
            f"AI response needed extra cleanup and hit a formatting snag{safe_hint}. Please click Generate again — we will retry cleanly.",
        )
    if isinstance(exc, (asyncio.TimeoutError, TimeoutError)):
        return (
            status.HTTP_504_GATEWAY_TIMEOUT,
            "AI generation took longer than expected. Please click Generate again (or split large units).",
        )
    msg_lower = str(exc).lower()
    if any(tok in msg_lower for tok in ("503", "unavailable", "overloaded", "high demand")):
        return (
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "AI models are temporarily experiencing high demand (503) even after automatic fallback models. Please wait a few seconds and click Generate again.",
        )
    if any(tok in msg_lower for tok in ("429", "resource_exhausted", "rate limit", "quota")):
        return (
            status.HTTP_429_TOO_MANY_REQUESTS,
            "AI provider rate limit reached temporarily. Please wait ~20 seconds and click Generate again.",
        )
    if any(tok in msg_lower for tok in ("timeout", "timed out")):
        return (
            status.HTTP_504_GATEWAY_TIMEOUT,
            "AI generation took longer than expected. Please click Generate again (or select fewer chapters at once).",
        )
    if any(tok in msg_lower for tok in ("target page", "browser has been closed", "chromium", "playwright")):
        return (
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "PDF renderer ran low on temporary memory. Please click Generate again.",
        )
    if any(
        tok in msg_lower
        for tok in ("api key", "api_key", "permission_denied", "unauthenticated", "consumer", "billing", "403")
    ):
        return (
            status.HTTP_502_BAD_GATEWAY,
            "Gemini API key on the cloud server was rejected or expired (400/403). Please update GEMINI_API_KEY in Render Environment Variables.",
        )
    err_tag = type(exc).__name__
    err_code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    raw_msg = str(exc).replace("\n", " ").strip()
    short_detail = ""
    if raw_msg and "AIza" not in raw_msg and "sk-" not in raw_msg and "http" not in raw_msg.lower():
        short_detail = f": {raw_msg[:140]}"
    code_prefix = f" {err_code}" if err_code else ""
    return (
        status.HTTP_502_BAD_GATEWAY,
        f"Generation encountered a temporary AI formatting or network issue ({err_tag}{code_prefix}{short_detail}). Please click Generate again.",
    )

_DOCUMENT_MODEL_BY_KIND: dict[OutputKind, Type[DocumentUnion]] = {
    OutputKind.SCHOOL_NOTES: SchoolNotesDocument,
    OutputKind.COLLEGE_NOTES: CollegeNotesDocument,
    OutputKind.CHEAT_SHEET: CheatSheetDocument,
    OutputKind.CBSE_PAPER: CbseQuestionPaperDocument,
    OutputKind.ASSIGNMENT_SOLUTIONS: AssignmentSolutionDocument,
}


def get_cache_service() -> CacheService:
    return CacheService()


def get_quota_service() -> QuotaService:
    return QuotaService()


def get_llm_router() -> LLMRouter:
    return LLMRouter()


def get_export_service() -> ExportService:
    return ExportService()


def _resolve_class_band(mode: GenerationMode, class_level: int | None) -> ClassBand:
    if mode == GenerationMode.COLLEGE_UG:
        return ClassBand.COLLEGE
    if class_level is not None and class_level <= 8:
        return ClassBand.CLASSES_6_8
    return ClassBand.CLASSES_9_12


def _scope_branding(output_kind: OutputKind, branding: BrandingConfig) -> BrandingConfig:
    """Attach institute branding exclusively to Test Series / Question Papers (`cbse_paper`)."""
    if output_kind != OutputKind.CBSE_PAPER:
        return BrandingConfig(enabled=False)
    return branding


def _extract_document_title(doc: DocumentUnion, fallback: str) -> str:
    if isinstance(doc, SchoolNotesDocument):
        return doc.chapter_title
    if isinstance(doc, CollegeNotesDocument):
        return doc.module_metadata.unit_title
    if isinstance(doc, CheatSheetDocument):
        return doc.title
    if isinstance(doc, CbseQuestionPaperDocument):
        return doc.paper_metadata.title
    if isinstance(doc, AssignmentSolutionDocument):
        return doc.assignment_title
    return fallback


async def _execute_generation(
    *,
    req: GenerateRequest,
    user: AuthenticatedUser,
    cache_service: CacheService,
    quota_service: QuotaService,
    llm_router: LLMRouter,
    export_service: ExportService,
    on_stage: Optional[Callable[[str], None]] = None,
) -> GenerateResponse:
    def _stage(text: str) -> None:
        if on_stage:
            on_stage(text)

    _stage("Checking shared study library cache...")
    class_band = _resolve_class_band(req.mode, req.class_level)
    effective_blueprint = req.blueprint_id or (
        f"CBSE_STD_{req.total_marks}M" if req.output_kind == OutputKind.CBSE_PAPER else None
    )
    effective_language = (
        OutputLanguage.FORMAL_ENGLISH
        if req.output_kind == OutputKind.CHEAT_SHEET
        else req.language
    )

    request_hash = compute_request_hash(
        input_pdf_hashes=req.input_pdf_hashes,
        mode=req.mode,
        class_level=req.class_level,
        subject=req.subject,
        language=req.language,
        output_kind=req.output_kind,
        blueprint_id=effective_blueprint,
        difficulty=req.difficulty if req.output_kind == OutputKind.CBSE_PAPER else None,
        reference_paper_hashes=req.reference_paper_hashes,
        map_chapters=req.map_chapters if req.output_kind == OutputKind.CBSE_PAPER else None,
        university=req.university,
        branch=req.branch,
        semester=req.semester,
        unit_code=req.unit_code,
    )

    # 1. Cross-user hash-based cache check (Rs. 0 LLM cost, 0 daily credits deducted)
    cached = cache_service.get_by_hash(request_hash)
    if cached is not None:
        _stage("Found in shared study library! Preparing your files...")
        cache_service.record_hit(user.user_id, cached.id)
        doc_cls = _DOCUMENT_MODEL_BY_KIND[req.output_kind]
        cached_doc = doc_cls.model_validate(cached.structured_json)
        cached_diagrams = [DiagramAsset.model_validate(d) for d in cached.diagram_manifest]
        meta = GenerationMeta(
            mode=req.mode,
            class_level=req.class_level,
            class_band=class_band,
            subject=req.subject,
            language=effective_language,
            output_kind=req.output_kind,
            model_used=LLMModelName(cached.llm_model_used),
            title=_extract_document_title(cached_doc, req.subject),
            source_chapters=[ch.name for ch in req.chapters],
        )
        payload = TopioRenderPayload(
            meta=meta,
            theme=class_band,
            branding=_scope_branding(req.output_kind, req.branding),
            diagrams=cached_diagrams,
            document=cached_doc,
        )
        artifacts = await export_service.render_exports(
            request_hash=request_hash,
            input_pdf_hashes=req.input_pdf_hashes,
            payload=payload,
            cached_output_id=cached.id,
            user_id=None if user.is_dev_bypass else user.user_id,
            was_cache_hit=True,
        )
        return GenerateResponse(
            request_hash=request_hash,
            job_id=artifacts.job_id,
            cache_hit=True,
            exports=ExportUrls(
                pdf_url=artifacts.pdf_url,
                pptx_url=artifacts.pptx_url,
                png_url=artifacts.png_url,
            ),
            payload=payload,
        )

    # 2. Cache miss -> atomic daily quota consumption before calling any LLM
    quota = quota_service.consume_credit(user.user_id, is_dev_bypass=user.is_dev_bypass)

    # 3. Route to OpenAI or Gemini with multi-model fallback
    _stage("Generating exam-ready material & visuals with AI...")
    combined_text = req.combined_text or "\n\n".join(
        f"=== {ch.name} ===\n{ch.content}" for ch in req.chapters
    )
    prompt_diagrams = [
        {
            "id": d.diagram_id,
            "description": d.ocr_caption or f"Figure from page {d.page_number or 1}",
        }
        for d in req.ingestion_diagrams
    ]

    router_req = RouterRequest(
        output_kind=req.output_kind,
        class_level=req.class_level,
        class_band=class_band,
        subject=req.subject,
        language=req.language.value,
        chapters=[{"name": ch.name, "content": ch.content} for ch in req.chapters],
        combined_text=combined_text,
        available_pdf_diagrams=prompt_diagrams,
        total_marks=req.total_marks,
        difficulty=req.difficulty,
        reference_paper_text=(req.reference_paper_text or "").strip() or None,
        map_chapters=[c.strip() for c in req.map_chapters if c and c.strip()],
        extracted_questions=[q.model_dump() for q in req.extracted_questions],
    )

    try:
        generated_doc, model_used = await llm_router.generate(router_req)
    except LLMGenerationError as exc:
        logger.warning("LLM validation error for %s: %s", req.output_kind.value, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "message": "AI response needed extra cleanup and hit a formatting snag. Please click Generate again.",
                "validation_errors": exc.errors,
            },
        ) from exc
    except Exception as exc:
        logger.exception("LLM provider failure during %s generation", req.output_kind.value)
        code, friendly = _friendly_generation_error(exc)
        raise HTTPException(status_code=code, detail=friendly) from exc

    # 4. Resolve PDF crops & web_search_query fallbacks into actual PNG assets
    _stage("Resolving diagrams, interactive plots & rendering PDF/PPTX...")
    resolved = await resolve_diagrams(
        document=generated_doc,
        ingestion_manifest=req.ingestion_diagrams,
        web_output_dir=_WEB_DIAGRAM_ROOT / request_hash,
    )

    # 5. Assemble TopioRenderPayload, render PDF/PNG/PPTX, and store in cross-user cache
    meta = GenerationMeta(
        mode=req.mode,
        class_level=req.class_level,
        class_band=class_band,
        subject=req.subject,
        language=effective_language,
        output_kind=req.output_kind,
        model_used=model_used,
        title=_extract_document_title(resolved.document, req.subject),
        source_chapters=[ch.name for ch in req.chapters],
    )
    payload = TopioRenderPayload(
        meta=meta,
        theme=class_band,
        branding=_scope_branding(req.output_kind, req.branding),
        diagrams=resolved.diagrams,
        document=resolved.document,
    )

    college_label_parts = [
        p
        for p in (
            req.university,
            req.branch,
            f"Sem {req.semester}" if req.semester else "",
            req.unit_code,
        )
        if p and str(p).strip()
    ]
    source_label = " · ".join(str(p).strip() for p in college_label_parts) if college_label_parts else None

    cached_id = cache_service.store_output(
        request_hash=request_hash,
        input_pdf_hashes=req.input_pdf_hashes,
        mode=req.mode.value,
        class_level=req.class_level,
        subject=req.subject,
        language=effective_language.value,
        output_kind=req.output_kind.value,
        blueprint_id=req.blueprint_id,
        llm_model_used=model_used.value,
        diagram_manifest=[d.model_dump(mode="json") for d in resolved.diagrams],
        structured_json=resolved.document.model_dump(mode="json"),
        user_id=None if user.is_dev_bypass else user.user_id,
        chapters=[ch.name for ch in req.chapters],
        source_label=source_label,
    )

    artifacts = await export_service.render_exports(
        request_hash=request_hash,
        input_pdf_hashes=req.input_pdf_hashes,
        payload=payload,
        cached_output_id=cached_id,
        user_id=None if user.is_dev_bypass else user.user_id,
        was_cache_hit=False,
    )

    return GenerateResponse(
        request_hash=request_hash,
        job_id=artifacts.job_id,
        cache_hit=False,
        quota_remaining=quota.remaining,
        daily_limit=quota.daily_limit,
        exports=ExportUrls(
            pdf_url=artifacts.pdf_url,
            pptx_url=artifacts.pptx_url,
            png_url=artifacts.png_url,
        ),
        payload=payload,
    )


@router.post("/generate", response_model=GenerateResponse, status_code=status.HTTP_200_OK)
async def generate_study_material(
    req: GenerateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    cache_service: CacheService = Depends(get_cache_service),
    quota_service: QuotaService = Depends(get_quota_service),
    llm_router: LLMRouter = Depends(get_llm_router),
    export_service: ExportService = Depends(get_export_service),
) -> GenerateResponse:
    return await _execute_generation(
        req=req,
        user=user,
        cache_service=cache_service,
        quota_service=quota_service,
        llm_router=llm_router,
        export_service=export_service,
    )


@router.post("/generate/start", response_model=GenerateJobStartResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_generation_job(
    req: GenerateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    cache_service: CacheService = Depends(get_cache_service),
    quota_service: QuotaService = Depends(get_quota_service),
    llm_router: LLMRouter = Depends(get_llm_router),
    export_service: ExportService = Depends(get_export_service),
) -> GenerateJobStartResponse:
    """Start async study-material generation immediately and return a pollable `job_id`."""
    _prune_old_jobs()
    job_id = uuid.uuid4().hex[:16]
    job_record: dict[str, Any] = {
        "job_id": job_id,
        "user_id": user.user_id,
        "status": "queued",
        "stage": "Checking shared study library cache...",
        "result": None,
        "error": None,
        "error_code": None,
        "created_at": time.monotonic(),
    }
    _GEN_JOBS[job_id] = job_record

    async def _runner() -> None:
        job_record["status"] = "running"
        try:
            res = await _execute_generation(
                req=req,
                user=user,
                cache_service=cache_service,
                quota_service=quota_service,
                llm_router=llm_router,
                export_service=export_service,
                on_stage=lambda st: job_record.__setitem__("stage", st),
            )
            job_record["result"] = res
            job_record["stage"] = "Completed"
            job_record["status"] = "completed"
        except Exception as exc:
            logger.warning("Async generation job %s failed: %s", job_id, exc)
            code, friendly = _friendly_generation_error(exc)
            job_record["error_code"] = code
            job_record["error"] = friendly
            job_record["stage"] = "Failed"
            job_record["status"] = "failed"

    task = asyncio.create_task(_runner())
    _BG_TASKS.add(task)
    task.add_done_callback(_BG_TASKS.discard)

    return GenerateJobStartResponse(
        job_id=job_id,
        status="queued",
        stage=job_record["stage"],
    )


@router.get("/generate/status/{job_id}", response_model=GenerateJobStatusResponse, status_code=status.HTTP_200_OK)
async def get_generation_job_status(
    job_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> GenerateJobStatusResponse:
    """Poll status and result for a generation job started via `POST /v1/generate/start`."""
    job = _GEN_JOBS.get(job_id)
    if not job or job.get("user_id") != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Generation job not found or expired.",
        )
    return GenerateJobStatusResponse(
        job_id=job_id,
        status=job["status"],
        stage=job["stage"],
        result=job.get("result"),
        error=job.get("error"),
        error_code=job.get("error_code"),
    )

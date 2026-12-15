"""FastAPI endpoint for multi-PDF upload, text extraction, and native diagram cropping."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import tempfile
from pathlib import Path
from typing import Optional

import fitz

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.core.auth import AuthenticatedUser, get_current_user
from app.schemas.common import DiagramAsset

from app.schemas.ingestion import (
    ExtractedQuestionItem,
    IngestResponse,
    NcertCatalogResponse,
    NcertIngestRequest,
    PromptDiagramItem,
    SyllabusExtractResponse,
    XeroxPagePreview,
    XeroxPdfResponse,
)
from app.services.llm.gemini_client import GeminiLLMClient
from app.services.ncert_service import (
    get_ncert_catalog,
    ingest_ncert_chapters,
    prepare_ncert_chapters,
)
from app.services.pdf_ingest.diagram_cropper import crop_diagrams_from_pdfs
from app.services.pdf_ingest.extractor import (
    extract_multiple_pdfs,
    extract_pdf_bytes,
    find_sparse_scanned_pages,
    render_pdf_pages_as_jpeg,
)
from app.services.pdf_ingest.question_parser import (
    ParsedExamPaperPayload,
    format_questions_as_text,
    parse_questions_from_xerox_pages,
)
from app.services.pdf_ingest.xerox_enhancer import (
    _measure_text_noise_ratio,
    enhance_pdf_to_xerox,
    get_xerox_artifact_path,
)


def _clean_extracted_title(raw_title: str, fallback_filename: str = "") -> str:
    """Reject garbled OCR header strings (like 'C-, - ~SfD 2,<:;') before populating UI titles."""
    cleaned = (raw_title or "").replace("\x00", "").strip()
    if not cleaned:
        return Path(fallback_filename).stem.replace("_", " ").strip() if fallback_filename else ""
    dense = "".join(cleaned.split())
    alnum_count = sum(1 for ch in dense if ch.isalnum())
    if alnum_count < 3 or (alnum_count / max(1, len(dense))) < 0.55 or _measure_text_noise_ratio(cleaned) >= 0.20:
        return Path(fallback_filename).stem.replace("_", " ").strip() if fallback_filename else ""
    return cleaned

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/pdfs", tags=["PDF Ingestion"])

_MAX_FILES_PER_REQUEST = 10
_MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB per PDF
_MAX_SYLLABUS_FILES = 5
_MAX_SYLLABUS_BYTES = 15 * 1024 * 1024  # 15 MB per syllabus pic/PDF
_MAX_PYQ_TOTAL_PAGES = 16  # Total page limit across up to 3 PYQ PDFs
_IMAGE_MIME_BY_EXT = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}
_INGEST_WORK_ROOT = Path(tempfile.gettempdir()) / "topio_ingest"
_OCR_PAGES_PER_BATCH = 3
_OCR_MAX_CONCURRENCY = 4
_MAX_INGEST_VISION_PAGES = 16


async def _ocr_pdf_pages_parallel(
    *,
    pdf_bytes: bytes,
    sha256_hash: str,
    filename: str,
    page_numbers: list[int],
    mode_hint: str,
    client: GeminiLLMClient,
    pre_rendered_pages: dict[int, bytes] | None = None,
) -> tuple[str, dict[int, str]]:
    """Run batched parallel Gemini Vision OCR on scanned PDF pages with SHA-256 disk cache."""
    if not page_numbers:
        return "", {}

    cache_path = _INGEST_WORK_ROOT / f"ocr_{sha256_hash[:24]}.json"
    cached_title = ""
    cached_pages: dict[int, str] = {}
    if cache_path.exists():
        try:
            cached_raw = json.loads(cache_path.read_text(encoding="utf-8"))
            cached_title = str(cached_raw.get("title") or "").strip()
            for k, v in (cached_raw.get("pages") or {}).items():
                if str(v or "").strip():
                    cached_pages[int(k)] = str(v).strip()
        except Exception:
            cached_title = ""
            cached_pages = {}

    missing_pages = [p for p in page_numbers if p not in cached_pages]
    if missing_pages:
        rendered: list[tuple[int, bytes]] = []
        raw_needed: list[int] = []
        for pno in missing_pages:
            if pre_rendered_pages and pno in pre_rendered_pages:
                rendered.append((pno, pre_rendered_pages[pno]))
            else:
                raw_needed.append(pno)
        if raw_needed:
            rendered.extend(
                await asyncio.to_thread(
                    render_pdf_pages_as_jpeg,
                    pdf_bytes,
                    raw_needed,
                    dpi=145,
                    quality=84,
                )
            )
            rendered.sort(key=lambda item: item[0])

        batches = [
            rendered[i : i + _OCR_PAGES_PER_BATCH]
            for i in range(0, len(rendered), _OCR_PAGES_PER_BATCH)
        ]
        sem = asyncio.Semaphore(_OCR_MAX_CONCURRENCY)

        async def _run_batch(batch: list[tuple[int, bytes]]) -> tuple[str, dict[int, str]]:
            async with sem:
                page_images = [
                    (pno, jb, "image/png" if jb[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg")
                    for pno, jb in batch
                ]
                return await client.extract_document_batch_from_images(
                    page_images=page_images,
                    source_name=filename,
                    mode_hint=mode_hint,
                )

        batch_results = await asyncio.gather(*(_run_batch(b) for b in batches))
        for b_title, b_pages in batch_results:
            if b_title and not cached_title:
                cached_title = b_title
            for pno, txt in b_pages.items():
                if txt.strip():
                    cached_pages[pno] = txt.strip()

        if cached_pages:
            try:
                _INGEST_WORK_ROOT.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(
                    json.dumps(
                        {
                            "title": cached_title,
                            "pages": {str(k): v for k, v in sorted(cached_pages.items())},
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
            except Exception:
                pass

    selected_pages = {p: cached_pages[p] for p in page_numbers if p in cached_pages}
    return cached_title, selected_pages


def _merge_ocr_into_document(doc, ocr_title: str, ocr_pages: dict[int, str]) -> None:
    """Populate OCR text into sparse pages of `ExtractedPdfDocument` and rebuild `full_text`."""
    if not ocr_pages and not ocr_title:
        return
    for page in doc.pages:
        ocr_txt = ocr_pages.get(page.page_number)
        if not ocr_txt:
            continue
        existing = (page.text or "").strip()
        page.text = f"{existing}\n{ocr_txt}".strip() if existing else ocr_txt

    doc.full_text = "\n\n".join(
        f"[Page {page.page_number}]\n{(page.text or '').strip()}"
        for page in doc.pages
        if (page.text or "").strip()
    ).strip()
    if ocr_title and (not doc.chapter_title or doc.chapter_title == Path(doc.filename).stem):
        doc.chapter_title = ocr_title


async def _run_xerox_pipeline_on_pdf(
    *,
    pdf_bytes: bytes,
    filename: str,
    parse_questions: bool = True,
    force_clean: bool = True,
    max_pages: int = 8,
    client: GeminiLLMClient | None = None,
) -> tuple[XeroxPdfResponse, ParsedExamPaperPayload, list[tuple[int, bytes]]]:
    """Run shadow-removing Xerox enhancer + sequential Question-by-Question Vision parser."""
    xerox_res = await asyncio.to_thread(
        enhance_pdf_to_xerox, pdf_bytes, filename, max_pages=max_pages, force=force_clean
    )
    source_hash = hashlib.sha256(pdf_bytes).hexdigest()

    parsed_payload = ParsedExamPaperPayload()
    diagrams: list[DiagramAsset] = []
    prompt_diagrams: list[PromptDiagramItem] = []
    combined_question_text = ""

    qcache_path = _INGEST_WORK_ROOT / f"qparse_{source_hash[:24]}.json"
    cache_hit = False
    if parse_questions and qcache_path.exists():
        try:
            raw_cached = json.loads(qcache_path.read_text(encoding="utf-8"))
            parsed_payload = ParsedExamPaperPayload.model_validate(raw_cached.get("payload") or {})
            diagrams = [DiagramAsset.model_validate(d) for d in (raw_cached.get("diagrams") or [])]
            prompt_diagrams = [
                PromptDiagramItem.model_validate(p) for p in (raw_cached.get("prompt_diagrams") or [])
            ]
            combined_question_text = format_questions_as_text(parsed_payload)
            cache_hit = bool(parsed_payload.questions)
        except Exception:
            cache_hit = False

    if parse_questions and not cache_hit and xerox_res.cleaned_page_images:
        try:
            diag_dir = _INGEST_WORK_ROOT / source_hash / "diagrams"
            parsed_payload, diagrams, prompt_diagrams = await asyncio.wait_for(
                parse_questions_from_xerox_pages(
                    cleaned_page_images=xerox_res.cleaned_page_images[:max(6, max_pages)],
                    filename=filename,
                    diagram_output_dir=diag_dir,
                    storage_prefix=f"extracted-diagrams/{source_hash}",
                    vision_client=client,
                ),
                timeout=45.0,
            )
            combined_question_text = format_questions_as_text(parsed_payload)
            if parsed_payload.questions:
                try:
                    _INGEST_WORK_ROOT.mkdir(parents=True, exist_ok=True)
                    qcache_path.write_text(
                        json.dumps(
                            {
                                "payload": parsed_payload.model_dump(mode="json"),
                                "diagrams": [d.model_dump(mode="json") for d in diagrams],
                                "prompt_diagrams": [p.model_dump(mode="json") for p in prompt_diagrams],
                            },
                            ensure_ascii=False,
                        ),
                        encoding="utf-8",
                    )
                except Exception:
                    pass
        except Exception as exc:
            # Keep Xerox enhancement artifacts working even if Vision API is temporarily slow/unavailable
            combined_question_text = ""
            logger.warning("Vision question parsing skipped/failed for %s: %s", filename, exc)

    page_previews = [
        XeroxPagePreview(
            page_number=i + 1,
            before_url=f"/v1/pdfs/xerox/{xerox_res.xerox_id}/before?page={i + 1}",
            after_url=f"/v1/pdfs/xerox/{xerox_res.xerox_id}/after?page={i + 1}",
        )
        for i in range(xerox_res.page_count)
    ]
    saved_pct = (
        max(0, round((1.0 - (xerox_res.xerox_size_kb / max(1, xerox_res.raw_size_kb))) * 100))
        if xerox_res.xerox_size_kb < xerox_res.raw_size_kb
        else 0
    )
    q_items = [
        ExtractedQuestionItem(
            question_number=q.question_number,
            unit=q.unit,
            marks=q.marks,
            question_text=q.question_text,
            topic_tag=q.topic_tag,
            has_diagram=q.has_diagram,
            diagram_caption=q.diagram_caption,
            page_number=q.page_number,
            diagram_id=q.diagram_id,
        )
        for q in parsed_payload.questions
    ]

    xerox_resp = XeroxPdfResponse(
        xerox_id=xerox_res.xerox_id,
        filename=filename,
        page_count=xerox_res.page_count,
        raw_size_kb=xerox_res.raw_size_kb,
        xerox_size_kb=xerox_res.xerox_size_kb,
        compression_saved_pct=saved_pct,
        needs_xerox=xerox_res.needs_xerox,
        detection_reason=xerox_res.detection_reason,
        xerox_pdf_url=f"/v1/pdfs/xerox/{xerox_res.xerox_id}/download",
        before_preview_url=f"/v1/pdfs/xerox/{xerox_res.xerox_id}/before?page=1",
        after_preview_url=f"/v1/pdfs/xerox/{xerox_res.xerox_id}/after?page=1",
        page_previews=page_previews,
        extracted_questions=q_items,
        diagrams=diagrams,
        available_pdf_diagrams=prompt_diagrams,
        combined_text_for_prompt=combined_question_text,
        source_hash=source_hash,
    )
    return xerox_resp, parsed_payload, xerox_res.cleaned_page_images


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_200_OK)
async def ingest_pdfs(
    files: list[UploadFile] = File(...),
    question_paper: bool = Query(default=False),
    user: AuthenticatedUser = Depends(get_current_user),
) -> IngestResponse:
    """Ingest 1-N uploaded PDFs, run Vision OCR on scanned pages, hash bundle, and crop native diagrams."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload at least one PDF file.",
        )
    if len(files) > _MAX_FILES_PER_REQUEST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {_MAX_FILES_PER_REQUEST} PDFs allowed per upload.",
        )

    loaded_files: list[tuple[str, bytes]] = []
    for upload in files:
        filename = upload.filename or "document.pdf"
        content = await upload.read()
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Uploaded file '{filename}' is empty.",
            )
        if len(content) > _MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File '{filename}' exceeds the 25 MB limit.",
            )
        loaded_files.append((filename, content))

    try:
        combined_hash, documents, _ = extract_multiple_pdfs(loaded_files, allow_empty=True)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    vision_client: GeminiLLMClient | None = None

    def _get_client() -> GeminiLLMClient:
        nonlocal vision_client
        if vision_client is None:
            vision_client = GeminiLLMClient(request_timeout_seconds=22.0)
        return vision_client

    skip_diagram_indices: set[int] = set()
    xerox_result: Optional[XeroxPdfResponse] = None
    all_extracted_questions: list[ExtractedQuestionItem] = []
    xerox_diagrams = []
    xerox_prompt_diagrams = []

    for idx, doc in enumerate(documents):
        raw_pdf_bytes = loaded_files[idx][1]
        sparse_pages = find_sparse_scanned_pages(doc, pdf_bytes=raw_pdf_bytes)
        should_xerox = bool(sparse_pages) or question_paper

        cleaned_page_map: dict[int, bytes] | None = None
        if should_xerox:
            xr_resp, _, cleaned_imgs = await _run_xerox_pipeline_on_pdf(
                pdf_bytes=raw_pdf_bytes,
                filename=doc.filename,
                parse_questions=question_paper,
                force_clean=bool(sparse_pages),
                client=_get_client() if question_paper else None,
            )
            cleaned_page_map = {pno: b for pno, b in cleaned_imgs}
            if xerox_result is None:
                xerox_result = xr_resp
            if xr_resp.extracted_questions:
                all_extracted_questions.extend(xr_resp.extracted_questions)
                xerox_diagrams.extend(xr_resp.diagrams)
                xerox_prompt_diagrams.extend(xr_resp.available_pdf_diagrams)
                # Prefer clean Xeroxed Question-by-Question extraction over broken PDF text
                if xr_resp.combined_text_for_prompt:
                    doc.full_text = xr_resp.combined_text_for_prompt
                    if xr_resp.extracted_questions[0].topic_tag:
                        doc.chapter_title = doc.chapter_title or Path(doc.filename).stem
            elif sparse_pages:
                # Clear garbled hidden OCR layer on photo pages before merging clean Vision OCR
                for p in doc.pages:
                    if p.page_number in sparse_pages:
                        p.text = ""

        if sparse_pages and not (question_paper and all_extracted_questions):
            target_pages = sparse_pages[:_MAX_INGEST_VISION_PAGES]
            try:
                ocr_title, ocr_pages = await _ocr_pdf_pages_parallel(
                    pdf_bytes=raw_pdf_bytes,
                    sha256_hash=doc.sha256_hash,
                    filename=doc.filename,
                    page_numbers=target_pages,
                    mode_hint="exam_or_notes",
                    client=_get_client(),
                    pre_rendered_pages=cleaned_page_map,
                )
            except Exception as exc:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Could not OCR scanned PDF '{doc.filename}': {exc}",
                ) from exc
            _merge_ocr_into_document(doc, ocr_title, ocr_pages)

        if not (doc.full_text or "").strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"PDF '{doc.filename}' yielded no readable text even after Vision OCR.",
            )

        if doc.page_count > 0 and (len(sparse_pages) >= max(1, int(doc.page_count * 0.6)) or question_paper):
            skip_diagram_indices.add(idx)

    combined_text = "\n\n".join(
        f"=== SOURCE PDF {d.pdf_index + 1}: {d.chapter_title} ({d.filename}) ===\n{d.full_text}"
        for d in documents
    )

    crop_dir = _INGEST_WORK_ROOT / combined_hash / "diagrams"
    diagrams, prompt_diagrams = await asyncio.to_thread(
        crop_diagrams_from_pdfs,
        loaded_files,
        crop_dir,
        f"extracted-diagrams/{combined_hash}",
        skip_pdf_indices=skip_diagram_indices,
    )
    diagrams = [*xerox_diagrams, *diagrams]
    prompt_diagrams = [*xerox_prompt_diagrams, *prompt_diagrams]

    return IngestResponse(
        combined_hash=combined_hash,
        pdf_count=len(documents),
        documents=documents,
        diagrams=diagrams,
        available_pdf_diagrams=prompt_diagrams,
        combined_text_for_prompt=combined_text,
        xerox=xerox_result,
        extracted_questions=all_extracted_questions,
    )


@router.get("/ncert/catalog", response_model=NcertCatalogResponse, status_code=status.HTTP_200_OK)
async def fetch_ncert_catalog(
    class_level: Optional[int] = Query(default=None, ge=6, le=12),
) -> NcertCatalogResponse:
    """Return official NCERT Classes 6-12 subjects, books, and chapters."""
    return get_ncert_catalog(class_level=class_level)


@router.post("/ncert/prepare", status_code=status.HTTP_200_OK)
async def prepare_ncert_selected_chapters(
    req: NcertIngestRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, list[int]]:
    """Warm-cache 1-N NCERT chapter PDFs in small batches before unified ingestion."""
    try:
        ready = await asyncio.to_thread(
            prepare_ncert_chapters,
            class_level=req.class_level,
            subject=req.subject,
            book_code=req.book_code,
            chapter_numbers=req.chapter_numbers,
        )
        return {"ready_chapters": ready}
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/ncert/ingest", response_model=IngestResponse, status_code=status.HTTP_200_OK)
async def ingest_ncert_selected_chapters(
    req: NcertIngestRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> IngestResponse:
    """Fetch 1-N selected NCERT official chapter PDFs and extract text & diagrams."""
    try:
        return await asyncio.to_thread(
            ingest_ncert_chapters,
            class_level=req.class_level,
            subject=req.subject,
            book_code=req.book_code,
            chapter_numbers=req.chapter_numbers,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


async def _extract_uploaded_text_bundle(
    files: list[UploadFile],
    *,
    max_files: int,
    max_bytes: int,
    label: str,
    max_scan_pages: int = 3,
    max_chars: int = 45000,
) -> SyllabusExtractResponse:
    """Shared extractor for syllabus photos/PDFs and optional college PYQ PDFs/images."""
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Please upload at least one {label} file.",
        )
    if len(files) > max_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {max_files} {label} files allowed per upload.",
        )

    titles: list[str] = []
    text_blocks: list[str] = []
    filenames: list[str] = []
    hashes: list[str] = []
    client: GeminiLLMClient | None = None

    def _get_vision_client() -> GeminiLLMClient:
        nonlocal client
        if client is None:
            client = GeminiLLMClient(request_timeout_seconds=22.0)
        return client

    pending_images: list[tuple[str, bytes, str]] = []
    xerox_result: Optional[XeroxPdfResponse] = None
    all_extracted_questions: list[ExtractedQuestionItem] = []
    xerox_diagrams = []
    xerox_prompt_diagrams = []
    is_question_paper = "question" in label.lower()
    total_pdf_pages = 0

    for idx, upload in enumerate(files):
        filename = upload.filename or f"{label}_{idx + 1}"
        ext = Path(filename).suffix.lower()
        ctype = (upload.content_type or "").lower()
        content = await upload.read()
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Uploaded file '{filename}' is empty.",
            )
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File '{filename}' exceeds the {max_bytes // (1024 * 1024)} MB limit.",
            )

        hashes.append(hashlib.sha256(content).hexdigest())
        is_pdf = ctype == "application/pdf" or ext == ".pdf" or content.lstrip().startswith(b"%PDF")
        img_mime = _IMAGE_MIME_BY_EXT.get(ext) or (ctype if ctype.startswith("image/") else None)

        if is_pdf:
            try:
                doc = extract_pdf_bytes(content, filename, idx, allow_empty=True)
            except ValueError as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

            if is_question_paper:
                total_pdf_pages += doc.page_count
                if total_pdf_pages > _MAX_PYQ_TOTAL_PAGES:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"Uploaded question papers total {total_pdf_pages} pages. "
                            f"Maximum {_MAX_PYQ_TOTAL_PAGES} pages allowed across up to {max_files} PYQ PDFs."
                        ),
                    )

            sparse_pages = find_sparse_scanned_pages(doc, pdf_bytes=content)
            extracted = (doc.full_text or "").replace("\x00", "").strip()
            noisy_ocr = bool(extracted) and _measure_text_noise_ratio(extracted) >= 0.20
            if noisy_ocr:
                extracted = ""
            needs_vision = is_question_paper or noisy_ocr or len(extracted) < 80 or (
                doc.page_count > 0 and len(sparse_pages) >= max(1, doc.page_count // 2)
            )
            if is_question_paper or (needs_vision and sparse_pages):
                xr_resp, parsed_payload, cleaned_imgs = await _run_xerox_pipeline_on_pdf(
                    pdf_bytes=content,
                    filename=filename,
                    parse_questions=is_question_paper,
                    force_clean=bool(sparse_pages or noisy_ocr),
                    max_pages=max_scan_pages,
                    client=_get_vision_client() if is_question_paper else None,
                )
                if xerox_result is None:
                    xerox_result = xr_resp
                if xr_resp.extracted_questions:
                    all_extracted_questions.extend(xr_resp.extracted_questions)
                    xerox_diagrams.extend(xr_resp.diagrams)
                    xerox_prompt_diagrams.extend(xr_resp.available_pdf_diagrams)
                    if parsed_payload.subject_name or parsed_payload.exam_title:
                        good_title = _clean_extracted_title(
                            " · ".join(p for p in (parsed_payload.exam_title, parsed_payload.paper_code, parsed_payload.subject_name) if p),
                            filename,
                        )
                        if good_title:
                            titles.append(good_title)
                    extracted = xr_resp.combined_text_for_prompt
                elif (sparse_pages or noisy_ocr) and len(extracted) < 120:
                    target_pages = (sparse_pages or [p.page_number for p in doc.pages])[:max_scan_pages]
                    cleaned_map = {pno: b for pno, b in cleaned_imgs}
                    try:
                        ocr_title, ocr_pages = await asyncio.wait_for(
                            _ocr_pdf_pages_parallel(
                                pdf_bytes=content,
                                sha256_hash=doc.sha256_hash,
                                filename=filename,
                                page_numbers=target_pages,
                                mode_hint=label,
                                client=_get_vision_client(),
                                pre_rendered_pages=cleaned_map,
                            ),
                            timeout=24.0,
                        )
                        if noisy_ocr:
                            for p in doc.pages:
                                if _measure_text_noise_ratio(p.text or "") >= 0.20:
                                    p.text = ""
                        _merge_ocr_into_document(doc, ocr_title, ocr_pages)
                        extracted = (doc.full_text or "").replace("\x00", "").strip()
                    except Exception as ocr_exc:
                        logger.warning("Fallback OCR skipped/timed out for %s: %s", filename, ocr_exc)

            if extracted:
                good_doc_title = _clean_extracted_title(doc.chapter_title or "", filename)
                if good_doc_title:
                    titles.append(good_doc_title)
                text_blocks.append(f"=== {filename} ===\n{extracted}")
        elif img_mime:
            pending_images.append((filename, content, img_mime))
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported {label} file '{filename}'. Upload PNG, JPG, WEBP, or PDF.",
            )
        filenames.append(filename)

    if pending_images:
        vision_client = _get_vision_client()
        if is_question_paper:
            # Wrap uploaded phone photos into a multi-page PDF and run the full Xerox + Question Parser
            buf_doc = fitz.open()
            try:
                for _, img_bytes, _ in pending_images:
                    img_page = buf_doc.new_page(width=595, height=842)
                    img_page.insert_image(img_page.rect, stream=img_bytes)
                bundle_pdf_bytes = buf_doc.tobytes(garbage=2, deflate=True)
            finally:
                buf_doc.close()

            xr_resp, parsed_payload, cleaned_imgs = await _run_xerox_pipeline_on_pdf(
                pdf_bytes=bundle_pdf_bytes,
                filename=pending_images[0][0],
                parse_questions=True,
                client=vision_client,
            )
            if xerox_result is None:
                xerox_result = xr_resp
            if xr_resp.extracted_questions:
                all_extracted_questions.extend(xr_resp.extracted_questions)
                xerox_diagrams.extend(xr_resp.diagrams)
                xerox_prompt_diagrams.extend(xr_resp.available_pdf_diagrams)
                if parsed_payload.subject_name or parsed_payload.exam_title:
                    titles.append(
                        " · ".join(p for p in (parsed_payload.exam_title, parsed_payload.paper_code, parsed_payload.subject_name) if p)
                    )
                text_blocks.append(xr_resp.combined_text_for_prompt)
            else:
                cleaned_map = {pno: b for pno, b in cleaned_imgs}
                sem = asyncio.Semaphore(_OCR_MAX_CONCURRENCY)

                async def _ocr_img(item: tuple[int, tuple[str, bytes, str]]) -> tuple[str, str]:
                    idx_i, (fname, img_bytes, mime) = item
                    use_bytes = cleaned_map.get(idx_i + 1, img_bytes)
                    if use_bytes[:8] == b"\x89PNG\r\n\x1a\n":
                        use_mime = "image/png"
                    elif use_bytes[:3] == b"\xff\xd8\xff":
                        use_mime = "image/jpeg"
                    else:
                        use_mime = mime
                    async with sem:
                        return await vision_client.extract_syllabus_from_image(
                            image_bytes=use_bytes, mime_type=use_mime, filename=fname
                        )

                img_results = await asyncio.gather(*(_ocr_img(pair) for pair in enumerate(pending_images)))
                for t, txt in img_results:
                    if t:
                        titles.append(t)
                    if txt:
                        text_blocks.append(txt)
        else:
            sem = asyncio.Semaphore(_OCR_MAX_CONCURRENCY)

            async def _ocr_img_plain(item: tuple[str, bytes, str]) -> tuple[str, str]:
                fname, img_bytes, mime = item
                async with sem:
                    return await vision_client.extract_syllabus_from_image(
                        image_bytes=img_bytes, mime_type=mime, filename=fname
                    )

            img_results = await asyncio.gather(*(_ocr_img_plain(item) for item in pending_images))
            for t, txt in img_results:
                if t:
                    titles.append(t)
                if txt:
                    text_blocks.append(txt)

    combined_text = "\n\n".join(b for b in text_blocks if b).strip()
    if len(combined_text) > max_chars:
        combined_text = combined_text[:max_chars] + "\n...[truncated for prompt budget]"
    if not combined_text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not detect readable text in the uploaded {label} file(s).",
        )

    return SyllabusExtractResponse(
        extracted_title=titles[0] if titles else "",
        extracted_text=combined_text,
        source_filenames=filenames,
        source_hashes=hashes,
        xerox=xerox_result,
        extracted_questions=all_extracted_questions,
        diagrams=xerox_diagrams,
        available_pdf_diagrams=xerox_prompt_diagrams,
    )


@router.post("/xerox", response_model=XeroxPdfResponse, status_code=status.HTTP_200_OK)
async def xerox_question_paper(
    file: UploadFile = File(...),
    parse_questions: bool = Query(default=True),
    user: AuthenticatedUser = Depends(get_current_user),
) -> XeroxPdfResponse:
    """Clean shadows/tilt from a photographed exam PDF or image into a crisp Xerox PDF & parse Q1..Qn."""
    filename = file.filename or "question_paper.pdf"
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > _MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 25 MB limit.",
        )

    ext = Path(filename).suffix.lower()
    ctype = (file.content_type or "").lower()
    is_pdf = ctype == "application/pdf" or ext == ".pdf" or content.lstrip().startswith(b"%PDF")
    if not is_pdf:
        img_mime = _IMAGE_MIME_BY_EXT.get(ext) or (ctype if ctype.startswith("image/") else None)
        if not img_mime:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported file. Upload a PDF or PNG/JPG/WEBP photo of the question paper.",
            )
        buf_doc = fitz.open()
        try:
            page = buf_doc.new_page(width=595, height=842)
            page.insert_image(page.rect, stream=content)
            content = buf_doc.tobytes(garbage=2, deflate=True)
        finally:
            buf_doc.close()

    client = GeminiLLMClient(request_timeout_seconds=22.0) if parse_questions else None
    xr_resp, _, _ = await _run_xerox_pipeline_on_pdf(
        pdf_bytes=content,
        filename=filename,
        parse_questions=parse_questions,
        force_clean=True,
        client=client,
    )
    return xr_resp


@router.get("/xerox/{xerox_id}/{artifact_kind}", status_code=status.HTTP_200_OK)
async def serve_xerox_artifact(
    xerox_id: str,
    artifact_kind: str,
    page: int = Query(default=1, ge=1, le=50),
) -> FileResponse:
    """Serve Xeroxed crisp PDF download or before/after comparison preview JPEGs."""
    kind_norm = artifact_kind.lower().strip()
    mapped = "pdf" if kind_norm in ("download", "pdf") else kind_norm
    path = get_xerox_artifact_path(xerox_id, mapped, page=page)
    if not path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Xerox artifact not found.")
    media_type = "application/pdf" if mapped == "pdf" else "image/jpeg"
    dl_name = f"topio_xerox_{xerox_id[:8]}.pdf" if mapped == "pdf" else f"{mapped}_p{page}.jpg"
    headers = {"Cache-Control": "public, max-age=3600"}
    if mapped == "pdf":
        headers["Content-Disposition"] = f'inline; filename="{dl_name}"'
    return FileResponse(path=str(path), media_type=media_type, headers=headers)


@router.post("/syllabus-extract", response_model=SyllabusExtractResponse, status_code=status.HTTP_200_OK)
async def extract_syllabus_upload(
    files: list[UploadFile] = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> SyllabusExtractResponse:
    """Extract readable syllabus units/topics from uploaded syllabus photos (PNG/JPG/WEBP) or PDFs."""
    return await _extract_uploaded_text_bundle(
        files,
        max_files=_MAX_SYLLABUS_FILES,
        max_bytes=_MAX_SYLLABUS_BYTES,
        label="syllabus",
        max_scan_pages=6,
    )


@router.post("/pyq-extract", response_model=SyllabusExtractResponse, status_code=status.HTTP_200_OK)
async def extract_pyq_upload(
    files: list[UploadFile] = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> SyllabusExtractResponse:
    """Extract previous-year / sample university question paper text from optional PDF/image uploads."""
    return await _extract_uploaded_text_bundle(
        files,
        max_files=3,
        max_bytes=_MAX_FILE_SIZE_BYTES,
        label="question paper",
        max_scan_pages=12,
    )

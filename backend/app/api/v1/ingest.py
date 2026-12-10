"""FastAPI endpoint for multi-PDF upload, text extraction, and native diagram cropping."""

from __future__ import annotations

import asyncio
import hashlib
import json
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status

from app.core.auth import AuthenticatedUser, get_current_user

from app.schemas.ingestion import (
    IngestResponse,
    NcertCatalogResponse,
    NcertIngestRequest,
    SyllabusExtractResponse,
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

router = APIRouter(prefix="/pdfs", tags=["PDF Ingestion"])

_MAX_FILES_PER_REQUEST = 10
_MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB per PDF
_MAX_SYLLABUS_FILES = 5
_MAX_SYLLABUS_BYTES = 15 * 1024 * 1024  # 15 MB per syllabus pic/PDF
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
        rendered = await asyncio.to_thread(
            render_pdf_pages_as_jpeg,
            pdf_bytes,
            missing_pages,
            dpi=125,
            quality=80,
        )
        batches = [
            rendered[i : i + _OCR_PAGES_PER_BATCH]
            for i in range(0, len(rendered), _OCR_PAGES_PER_BATCH)
        ]
        sem = asyncio.Semaphore(_OCR_MAX_CONCURRENCY)

        async def _run_batch(batch: list[tuple[int, bytes]]) -> tuple[str, dict[int, str]]:
            async with sem:
                page_images = [(pno, jb, "image/jpeg") for pno, jb in batch]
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


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_200_OK)
async def ingest_pdfs(
    files: list[UploadFile] = File(...),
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
            vision_client = GeminiLLMClient()
        return vision_client

    skip_diagram_indices: set[int] = set()
    for idx, doc in enumerate(documents):
        sparse_pages = find_sparse_scanned_pages(doc)
        if sparse_pages:
            target_pages = sparse_pages[:_MAX_INGEST_VISION_PAGES]
            try:
                ocr_title, ocr_pages = await _ocr_pdf_pages_parallel(
                    pdf_bytes=loaded_files[idx][1],
                    sha256_hash=doc.sha256_hash,
                    filename=doc.filename,
                    page_numbers=target_pages,
                    mode_hint="exam_or_notes",
                    client=_get_client(),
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

        if doc.page_count > 0 and len(sparse_pages) >= max(1, int(doc.page_count * 0.6)):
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

    return IngestResponse(
        combined_hash=combined_hash,
        pdf_count=len(documents),
        documents=documents,
        diagrams=diagrams,
        available_pdf_diagrams=prompt_diagrams,
        combined_text_for_prompt=combined_text,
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
            client = GeminiLLMClient()
        return client

    pending_images: list[tuple[str, bytes, str]] = []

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

            sparse_pages = find_sparse_scanned_pages(doc)
            extracted = (doc.full_text or "").strip()
            needs_vision = len(extracted) < 80 or (
                doc.page_count > 0 and len(sparse_pages) >= max(1, doc.page_count // 2)
            )
            if needs_vision and sparse_pages:
                target_pages = sparse_pages[:max_scan_pages]
                ocr_title, ocr_pages = await _ocr_pdf_pages_parallel(
                    pdf_bytes=content,
                    sha256_hash=doc.sha256_hash,
                    filename=filename,
                    page_numbers=target_pages,
                    mode_hint=label,
                    client=_get_vision_client(),
                )
                _merge_ocr_into_document(doc, ocr_title, ocr_pages)
                extracted = (doc.full_text or "").strip()

            if extracted:
                if doc.chapter_title:
                    titles.append(doc.chapter_title)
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
        sem = asyncio.Semaphore(_OCR_MAX_CONCURRENCY)

        async def _ocr_img(item: tuple[str, bytes, str]) -> tuple[str, str]:
            fname, img_bytes, mime = item
            async with sem:
                return await vision_client.extract_syllabus_from_image(
                    image_bytes=img_bytes,
                    mime_type=mime,
                    filename=fname,
                )

        img_results = await asyncio.gather(*(_ocr_img(item) for item in pending_images))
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
    )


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

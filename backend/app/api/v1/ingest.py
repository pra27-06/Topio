"""FastAPI endpoint for multi-PDF upload, text extraction, and native diagram cropping."""

from __future__ import annotations

import asyncio
import hashlib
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
from app.services.pdf_ingest.extractor import extract_multiple_pdfs, extract_pdf_bytes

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


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_200_OK)
async def ingest_pdfs(
    files: list[UploadFile] = File(...),
    user: AuthenticatedUser = Depends(get_current_user),
) -> IngestResponse:
    """Ingest 1-N uploaded PDFs, extract page text, hash bundle, and crop native diagrams."""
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
        combined_hash, documents, combined_text = extract_multiple_pdfs(loaded_files)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    crop_dir = _INGEST_WORK_ROOT / combined_hash / "diagrams"
    diagrams, prompt_diagrams = crop_diagrams_from_pdfs(
        files=loaded_files,
        output_dir=crop_dir,
        storage_prefix=f"extracted-diagrams/{combined_hash}",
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
                doc = extract_pdf_bytes(content, filename, idx)
            except ValueError as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
            extracted = (doc.full_text or "").strip()
            if len(extracted) >= 40:
                if doc.chapter_title:
                    titles.append(doc.chapter_title)
                text_blocks.append(f"=== {filename} ===\n{extracted}")
            else:
                import fitz

                pdf_doc = fitz.open(stream=content, filetype="pdf")
                try:
                    for p_i in range(min(max_scan_pages, pdf_doc.page_count)):
                        png_bytes = pdf_doc.load_page(p_i).get_pixmap(dpi=150).tobytes("png")
                        t, txt = await _get_vision_client().extract_syllabus_from_image(
                            image_bytes=png_bytes,
                            mime_type="image/png",
                            filename=f"{filename}#page{p_i + 1}",
                        )
                        if t:
                            titles.append(t)
                        if txt:
                            text_blocks.append(txt)
                finally:
                    pdf_doc.close()
        elif img_mime:
            t, txt = await _get_vision_client().extract_syllabus_from_image(
                image_bytes=content,
                mime_type=img_mime,
                filename=filename,
            )
            if t:
                titles.append(t)
            if txt:
                text_blocks.append(txt)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported {label} file '{filename}'. Upload PNG, JPG, WEBP, or PDF.",
            )
        filenames.append(filename)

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
        max_scan_pages=3,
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
        max_scan_pages=6,
    )

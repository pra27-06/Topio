"""FastAPI endpoint for multi-PDF upload, text extraction, and native diagram cropping."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile, status

from app.schemas.ingestion import (
    IngestResponse,
    NcertCatalogResponse,
    NcertIngestRequest,
)
from app.services.ncert_service import (
    get_ncert_catalog,
    ingest_ncert_chapters,
    prepare_ncert_chapters,
)
from app.services.pdf_ingest.diagram_cropper import crop_diagrams_from_pdfs
from app.services.pdf_ingest.extractor import extract_multiple_pdfs

router = APIRouter(prefix="/pdfs", tags=["PDF Ingestion"])

_MAX_FILES_PER_REQUEST = 10
_MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB per PDF
_INGEST_WORK_ROOT = Path(tempfile.gettempdir()) / "topio_ingest"


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_200_OK)
async def ingest_pdfs(files: list[UploadFile] = File(...)) -> IngestResponse:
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
async def prepare_ncert_selected_chapters(req: NcertIngestRequest) -> dict[str, list[int]]:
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
async def ingest_ncert_selected_chapters(req: NcertIngestRequest) -> IngestResponse:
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

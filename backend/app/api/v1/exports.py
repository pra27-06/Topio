"""Export download endpoints: GET /v1/exports/{job_id}/pdf|pptx|png."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse, RedirectResponse

from app.core.supabase_client import get_supabase_admin
from app.services.renderers.export_service import get_export_dir

router = APIRouter(prefix="/exports", tags=["Exports"])

_JOB_ID_RE = re.compile(r"^[a-f0-9]{12,64}$")
_SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{2,80}$")
_INGEST_WORK_ROOT = Path(tempfile.gettempdir()) / "topio_ingest"


def _validate_job_id(job_id: str) -> None:
    if not _JOB_ID_RE.match(job_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid export job_id format.",
        )


def _try_signed_redirect(job_id: str, filename: str) -> RedirectResponse | None:
    sb = get_supabase_admin()
    if sb is None:
        return None
    try:
        res = sb.storage.from_("generated-exports").create_signed_url(f"{job_id}/{filename}", 3600)
        url = res.get("signedURL") or res.get("signedUrl")
        if url:
            return RedirectResponse(url=url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    except Exception:
        return None
    return None


@router.get("/{job_id}/pdf")
def download_pdf(job_id: str):
    _validate_job_id(job_id)
    local_file = get_export_dir(job_id) / "output.pdf"
    if local_file.exists():
        return FileResponse(
            path=local_file,
            media_type="application/pdf",
            filename=f"topio_{job_id}.pdf",
        )
    redirect = _try_signed_redirect(job_id, "output.pdf")
    if redirect:
        return redirect
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF export not found.")


@router.get("/{job_id}/pptx")
def download_pptx(job_id: str):
    _validate_job_id(job_id)
    local_file = get_export_dir(job_id) / "presentation.pptx"
    if local_file.exists():
        return FileResponse(
            path=local_file,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            filename=f"topio_{job_id}.pptx",
        )
    redirect = _try_signed_redirect(job_id, "presentation.pptx")
    if redirect:
        return redirect
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PPTX export not found.")


@router.get("/{job_id}/png")
def download_png(job_id: str):
    _validate_job_id(job_id)
    export_dir = get_export_dir(job_id)
    for fname in ("cheat_sheet_a4.png", "cheat_sheet_9_16.png"):
        local_file = export_dir / fname
        if local_file.exists():
            return FileResponse(
                path=local_file,
                media_type="image/png",
                filename=f"topio_{job_id}_A4.png",
            )
    for fname in ("cheat_sheet_a4.png", "cheat_sheet_9_16.png"):
        redirect = _try_signed_redirect(job_id, fname)
        if redirect:
            return redirect
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PNG export not found.")


@router.get("/diagram/{diagram_id}")
def serve_resolved_diagram(
    diagram_id: str,
    combined_hash: Optional[str] = Query(default=None),
    request_hash: Optional[str] = Query(default=None),
):
    """Serve a cropped PDF or web-fetched diagram PNG for the in-app NotesReader."""
    if not _SAFE_ID_RE.match(diagram_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid diagram_id.")

    candidates: list[Path] = []
    if combined_hash and _SAFE_ID_RE.match(combined_hash):
        candidates.append(_INGEST_WORK_ROOT / combined_hash / "diagrams" / f"{diagram_id}.png")
    if request_hash and _SAFE_ID_RE.match(request_hash):
        candidates.append(_INGEST_WORK_ROOT / "web_diagrams" / request_hash / f"{diagram_id}.png")

    for path in candidates:
        if path.exists():
            return FileResponse(path=path, media_type="image/png")

    # Fallback search inside known ingest/web directories when query hashes are omitted
    for match in _INGEST_WORK_ROOT.rglob(f"{diagram_id}.png"):
        if match.is_file():
            return FileResponse(path=match, media_type="image/png")

    # Supabase Storage fallback when Render container filesystem restarted
    sb = get_supabase_admin()
    if sb is not None:
        remote_candidates = [f"{diagram_id}.png", f"ncert_shared/{diagram_id}.png"]
        if combined_hash and _SAFE_ID_RE.match(combined_hash):
            remote_candidates.insert(0, f"extracted-diagrams/{combined_hash}/{diagram_id}.png")
        for remote_key in remote_candidates:
            try:
                res = sb.storage.from_("extracted-diagrams").create_signed_url(remote_key, 3600)
                url = res.get("signedURL") or res.get("signedUrl")
                if url:
                    return RedirectResponse(url=url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
            except Exception:
                continue

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diagram image not found.")

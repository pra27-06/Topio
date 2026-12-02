"""Export download endpoints: GET /v1/exports/{job_id}/pdf|pptx|png."""

from __future__ import annotations

import re

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse, RedirectResponse

from app.core.supabase_client import get_supabase_admin
from app.services.renderers.export_service import get_export_dir

router = APIRouter(prefix="/exports", tags=["Exports"])

_JOB_ID_RE = re.compile(r"^[a-f0-9]{12,64}$")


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
    local_file = get_export_dir(job_id) / "cheat_sheet_9_16.png"
    if local_file.exists():
        return FileResponse(
            path=local_file,
            media_type="image/png",
            filename=f"topio_{job_id}_9_16.png",
        )
    redirect = _try_signed_redirect(job_id, "cheat_sheet_9_16.png")
    if redirect:
        return redirect
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PNG export not found.")

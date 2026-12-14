"""Export orchestration for PDF, 9:16 PNG, PPTX, and Rs. 0 LLM institute re-stamping."""

from __future__ import annotations

import hashlib
import json
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from app.core.supabase_client import get_supabase_admin
from app.schemas.cheatsheet import CheatSheetDocument
from app.schemas.college_notes import CollegeNotesDocument
from app.schemas.common import DiagramAsset
from app.schemas.envelope import TopioRenderPayload
from app.schemas.notes import SchoolNotesDocument
from app.services.pdf_ingest.extractor import compute_combined_hash
from app.services.renderers.pdf_renderer import render_pdf_and_png
from app.services.renderers.pptx_renderer import render_pptx

_EXPORTS_ROOT = Path(tempfile.gettempdir()) / "topio_exports"
_INGEST_WORK_ROOT = Path(tempfile.gettempdir()) / "topio_ingest"
_WEB_DIAGRAM_ROOT = _INGEST_WORK_ROOT / "web_diagrams"


@dataclass
class ExportArtifacts:
    job_id: str
    pdf_path: Optional[Path] = None
    png_path: Optional[Path] = None
    pptx_path: Optional[Path] = None
    pdf_url: Optional[str] = None
    png_url: Optional[str] = None
    pptx_url: Optional[str] = None


def compute_export_job_id(request_hash: str, payload: TopioRenderPayload) -> str:
    branding_key = json.dumps(payload.branding.model_dump(mode="json"), sort_keys=True)
    return hashlib.sha256(f"{request_hash}|{branding_key}".encode("utf-8")).hexdigest()[:20]


def get_export_dir(job_id: str) -> Path:
    return _EXPORTS_ROOT / job_id


def _resolve_diagram_files(
    diagrams: list[DiagramAsset],
    input_pdf_hashes: list[str],
    request_hash: str,
    supabase_client: Optional[Any],
    scratch_dir: Path,
) -> dict[str, Path]:
    resolved: dict[str, Path] = {}
    combined_pdf_hash = compute_combined_hash(input_pdf_hashes) if input_pdf_hashes else ""

    for asset in diagrams:
        candidates = [
            Path(asset.storage_path),
            _INGEST_WORK_ROOT / combined_pdf_hash / "diagrams" / f"{asset.diagram_id}.png",
            _WEB_DIAGRAM_ROOT / request_hash / f"{asset.diagram_id}.png",
        ]
        found = next((p for p in candidates if p.exists()), None)

        if found is None and supabase_client is not None:
            remote_keys = list(
                dict.fromkeys(
                    [
                        asset.storage_path,
                        f"ncert_shared/{asset.diagram_id}.png",
                        f"{asset.diagram_id}.png",
                    ]
                )
            )
            for remote_key in remote_keys:
                try:
                    raw = supabase_client.storage.from_("extracted-diagrams").download(remote_key)
                    if raw:
                        dl_path = scratch_dir / f"{asset.diagram_id}.png"
                        dl_path.parent.mkdir(parents=True, exist_ok=True)
                        dl_path.write_bytes(raw)
                        found = dl_path
                        break
                except Exception:
                    found = None

        if found is not None:
            resolved[asset.diagram_id] = found
    return resolved


class ExportService:
    """Renders PDF/PNG/PPTX files, supports Rs. 0 LLM re-stamping, and uploads to Supabase."""

    def __init__(self, supabase_client: Optional[Any] = None, exports_root: Optional[Path] = None) -> None:
        self._sb = supabase_client if supabase_client is not None else get_supabase_admin()
        self._exports_root = exports_root or _EXPORTS_ROOT

    async def render_exports(
        self,
        *,
        request_hash: str,
        input_pdf_hashes: list[str],
        payload: TopioRenderPayload,
        cached_output_id: Optional[str] = None,
        user_id: Optional[str] = None,
        was_cache_hit: bool = False,
    ) -> ExportArtifacts:
        job_id = compute_export_job_id(request_hash, payload)
        export_dir = self._exports_root / job_id
        export_dir.mkdir(parents=True, exist_ok=True)

        is_notes = isinstance(payload.document, (SchoolNotesDocument, CollegeNotesDocument))
        is_cheat_sheet = isinstance(payload.document, CheatSheetDocument)

        pdf_path = export_dir / "output.pdf"
        png_path = (export_dir / "cheat_sheet_9_16.png") if is_cheat_sheet else None
        pptx_path = (export_dir / "presentation.pptx") if is_notes else None

        needs_render = not pdf_path.exists()
        if is_cheat_sheet and (png_path is None or not png_path.exists()):
            needs_render = True
        if is_notes and (pptx_path is None or not pptx_path.exists()):
            needs_render = True

        if needs_render and was_cache_hit and self._sb is not None:
            try:
                listed = self._sb.storage.from_("generated-exports").list(path=job_id) or []
                names = {str(item.get("name") or "") for item in listed if isinstance(item, dict)}
                has_pdf = "output.pdf" in names
                has_png = (not is_cheat_sheet) or (
                    "cheat_sheet_9_16.png" in names or "cheat_sheet_a4.png" in names
                )
                has_pptx = (not is_notes) or ("presentation.pptx" in names)
                if has_pdf and has_png and has_pptx:
                    pdf_signed = self._sb.storage.from_("generated-exports").create_signed_url(
                        f"{job_id}/output.pdf", 3600
                    )
                    pdf_url_fast = pdf_signed.get("signedURL") or pdf_signed.get("signedUrl")
                    png_url_fast = None
                    if is_cheat_sheet:
                        png_key = "cheat_sheet_9_16.png" if "cheat_sheet_9_16.png" in names else "cheat_sheet_a4.png"
                        png_signed = self._sb.storage.from_("generated-exports").create_signed_url(
                            f"{job_id}/{png_key}", 3600
                        )
                        png_url_fast = png_signed.get("signedURL") or png_signed.get("signedUrl")
                    pptx_url_fast = None
                    if is_notes:
                        pptx_signed = self._sb.storage.from_("generated-exports").create_signed_url(
                            f"{job_id}/presentation.pptx", 3600
                        )
                        pptx_url_fast = pptx_signed.get("signedURL") or pptx_signed.get("signedUrl")
                    if pdf_url_fast:
                        return ExportArtifacts(
                            job_id=job_id,
                            pdf_path=None,
                            png_path=None,
                            pptx_path=None,
                            pdf_url=pdf_url_fast,
                            png_url=png_url_fast,
                            pptx_url=pptx_url_fast,
                        )
            except Exception:
                pass

        if needs_render:
            diagram_map = _resolve_diagram_files(
                payload.diagrams,
                input_pdf_hashes,
                request_hash,
                self._sb,
                export_dir / "assets",
            )
            logo_path: Path | None = None
            if payload.branding.enabled and payload.branding.logo_storage_path:
                lp = Path(payload.branding.logo_storage_path)
                if lp.exists():
                    logo_path = lp
                elif self._sb is not None:
                    try:
                        logo_bytes = self._sb.storage.from_("institute-logos").download(
                            payload.branding.logo_storage_path
                        )
                        if logo_bytes:
                            logo_path = export_dir / "assets" / "logo.png"
                            logo_path.parent.mkdir(parents=True, exist_ok=True)
                            logo_path.write_bytes(logo_bytes)
                    except Exception:
                        logo_path = None

            pdf_res = await render_pdf_and_png(
                payload,
                export_dir,
                diagram_file_map=diagram_map,
                logo_file_path=logo_path,
            )
            pdf_path = pdf_res.pdf_path
            png_path = pdf_res.png_path

            if is_notes:
                pptx_path = render_pptx(
                    payload,
                    export_dir,
                    diagram_file_map=diagram_map,
                    logo_file_path=logo_path,
                )

        pdf_url = f"/v1/exports/{job_id}/pdf"
        png_url = f"/v1/exports/{job_id}/png" if (png_path and png_path.exists()) else None
        pptx_url = f"/v1/exports/{job_id}/pptx" if (pptx_path and pptx_path.exists()) else None

        if self._sb is not None:
            remote_pdf = f"{job_id}/output.pdf"
            remote_png = f"{job_id}/cheat_sheet_9_16.png" if png_path and png_path.exists() else None
            remote_pptx = f"{job_id}/presentation.pptx" if pptx_path and pptx_path.exists() else None

            try:
                self._sb.storage.from_("generated-exports").upload(
                    remote_pdf, pdf_path.read_bytes(), {"content-type": "application/pdf", "upsert": "true"}
                )
                signed_pdf = self._sb.storage.from_("generated-exports").create_signed_url(remote_pdf, 3600)
                pdf_url = signed_pdf.get("signedURL") or signed_pdf.get("signedUrl") or pdf_url

                if remote_png and png_path:
                    self._sb.storage.from_("generated-exports").upload(
                        remote_png, png_path.read_bytes(), {"content-type": "image/png", "upsert": "true"}
                    )
                    signed_png = self._sb.storage.from_("generated-exports").create_signed_url(remote_png, 3600)
                    png_url = signed_png.get("signedURL") or signed_png.get("signedUrl") or png_url

                if remote_pptx and pptx_path:
                    self._sb.storage.from_("generated-exports").upload(
                        remote_pptx,
                        pptx_path.read_bytes(),
                        {
                            "content-type": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
                            "upsert": "true",
                        },
                    )
                    signed_pptx = self._sb.storage.from_("generated-exports").create_signed_url(remote_pptx, 3600)
                    pptx_url = signed_pptx.get("signedURL") or signed_pptx.get("signedUrl") or pptx_url

                if cached_output_id and user_id and was_cache_hit:
                    self._sb.table("user_generations").insert(
                        {
                            "user_id": user_id,
                            "cached_output_id": cached_output_id,
                            "branded_pdf_path": remote_pdf if payload.branding.enabled else None,
                            "branded_png_path": remote_png if payload.branding.enabled else None,
                            "branded_pptx_path": remote_pptx if payload.branding.enabled else None,
                            "was_cache_hit": True,
                        }
                    ).execute()
            except Exception:
                # Fall back gracefully to local /v1/exports/{job_id}/... streaming endpoints
                pass

        return ExportArtifacts(
            job_id=job_id,
            pdf_path=pdf_path,
            png_path=png_path,
            pptx_path=pptx_path,
            pdf_url=pdf_url,
            png_url=png_url,
            pptx_url=pptx_url,
        )

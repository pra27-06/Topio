"""Public SEO-indexed Study Library Vault endpoints (zero-cost cached notes & PYQs)."""

from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.supabase_client import get_supabase_admin

router = APIRouter(prefix="/library", tags=["Public Library"])
logger = logging.getLogger(__name__)


@router.get("/public", status_code=status.HTTP_200_OK)
def list_public_study_library(
    response: Response,
    q: Optional[str] = Query(default=None),
    output_kind: Optional[str] = Query(default=None),
    limit: int = Query(default=36, ge=1, le=100),
) -> dict[str, Any]:
    """Return sanitized public study entries from Supabase `shared_study_library`."""
    response.headers["Cache-Control"] = "public, max-age=300"
    sb = get_supabase_admin()
    if sb is None:
        return {"items": [], "total": 0}

    try:
        query = (
            sb.table("shared_study_library")
            .select("id, output_kind, class_level, subject, chapter_names, difficulty, language, source_label, created_at")
            .neq("output_kind", "ncert_chapter_cache")
            .order("created_at", desc=True)
            .limit(limit)
        )
        if output_kind:
            query = query.eq("output_kind", output_kind)
        res = query.execute()
        rows = res.data or []
        if q and q.strip():
            needle = q.strip().lower()
            rows = [
                r
                for r in rows
                if needle
                in f"{r.get('subject', '')} {r.get('source_label', '')} {' '.join(r.get('chapter_names') or [])}".lower()
            ]
        return {"items": rows, "total": len(rows)}
    except Exception as exc:
        logger.warning("Failed to list public study library: %s", exc)
        return {"items": [], "total": 0}


@router.get("/public/{item_id}", status_code=status.HTTP_200_OK)
def get_public_library_item(item_id: str, response: Response) -> dict[str, Any]:
    """Fetch a single cached study guide by UUID for public SEO viewer pages."""
    response.headers["Cache-Control"] = "public, max-age=600"
    sb = get_supabase_admin()
    if sb is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Library unavailable.")
    try:
        res = (
            sb.table("shared_study_library")
            .select("id, output_kind, class_level, subject, chapter_names, difficulty, language, source_label, payload_json, created_at")
            .eq("id", item_id)
            .neq("output_kind", "ncert_chapter_cache")
            .limit(1)
            .execute()
        )
        if not res.data:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study item not found.")
        return res.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

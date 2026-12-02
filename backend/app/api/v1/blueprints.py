"""CBSE Blueprints listing endpoint (Supabase `cbse_blueprints` + built-in 40M/80M configs)."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Query

from app.core.supabase_client import get_supabase_admin
from app.services.llm.prompts.cbse_and_college import CBSE_BLUEPRINTS

router = APIRouter(prefix="/cbse", tags=["CBSE Blueprints"])


@router.get("/blueprints")
def list_cbse_blueprints(
    class_level: Optional[int] = Query(default=None, ge=6, le=12),
    subject: Optional[str] = Query(default=None),
) -> dict[str, Any]:
    """Return CBSE blueprints from Supabase with fallback to standard 40M & 80M configs."""
    db_rows: list[dict[str, Any]] = []
    sb = get_supabase_admin()
    if sb is not None:
        try:
            query = sb.table("cbse_blueprints").select("*")
            if class_level is not None:
                query = query.eq("class_level", class_level)
            if subject:
                query = query.ilike("subject", subject)
            resp = query.execute()
            db_rows = list(getattr(resp, "data", None) or [])
        except Exception:
            db_rows = []

    return {
        "standard_blueprints": list(CBSE_BLUEPRINTS.values()),
        "database_blueprints": db_rows,
    }

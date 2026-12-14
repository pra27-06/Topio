"""College & Delhi University Syllabus Catalog endpoints."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Query, Response, status

from app.services.college_catalog_service import get_college_catalog

router = APIRouter(prefix="/college", tags=["College Catalog"])


@router.get("/catalog", status_code=status.HTTP_200_OK)
def fetch_college_catalog(
    response: Response,
    university: Optional[str] = Query(default=None),
    branch: Optional[str] = Query(default=None),
    semester: Optional[int] = Query(default=None, ge=1, le=8),
) -> dict[str, Any]:
    """Return Delhi University / B.Tech syllabus catalog (GGSIPU, DTU, NSUT, IGDTUW, IIITD, NITD, IITD)."""
    response.headers["Cache-Control"] = "public, max-age=3600"
    return get_college_catalog(university=university, branch=branch, semester=semester)

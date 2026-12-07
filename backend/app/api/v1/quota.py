"""Current user quota & plan status endpoint: GET /v1/me/quota."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends

from app.core.auth import AuthenticatedUser, get_current_user
from app.core.supabase_client import get_supabase_admin

router = APIRouter(prefix="/me", tags=["Account"])

_IST = timezone(timedelta(hours=5, minutes=30))


@router.get("/quota")
def get_my_quota(user: AuthenticatedUser = Depends(get_current_user)) -> dict:
    """Return remaining daily credits and subscription tier for the navbar badge."""
    sb = get_supabase_admin()
    if sb is None or user.is_dev_bypass:
        is_teacher = user.role == "institute_admin" or user.is_dev_bypass
        return {
            "user_id": user.user_id,
            "tier": "institute_pro" if user.is_dev_bypass else "free",
            "daily_limit": 3,
            "used": 0,
            "remaining": 3,
            "allow_institute_branding": is_teacher,
            "is_dev_bypass": user.is_dev_bypass,
        }

    daily_limit = 3
    tier = "free"
    allow_branding = False
    used = 0

    try:
        sub_resp = (
            sb.table("subscriptions")
            .select("tier, daily_generation_limit, allow_institute_branding")
            .eq("user_id", user.user_id)
            .limit(1)
            .execute()
        )
        sub_rows = getattr(sub_resp, "data", None) or []
        if sub_rows:
            tier = str(sub_rows[0].get("tier", "free"))
            daily_limit = int(sub_rows[0].get("daily_generation_limit", 3))
            allow_branding = bool(sub_rows[0].get("allow_institute_branding", False))

        today_ist = datetime.now(_IST).date().isoformat()
        usage_resp = (
            sb.table("daily_usage")
            .select("generations_used")
            .eq("user_id", user.user_id)
            .eq("usage_date", today_ist)
            .limit(1)
            .execute()
        )
        usage_rows = getattr(usage_resp, "data", None) or []
        if usage_rows:
            used = int(usage_rows[0].get("generations_used", 0))
    except Exception:
        pass

    return {
        "user_id": user.user_id,
        "tier": tier,
        "daily_limit": daily_limit,
        "used": used,
        "remaining": max(daily_limit - used, 0),
        "allow_institute_branding": allow_branding,
        "is_dev_bypass": user.is_dev_bypass,
    }

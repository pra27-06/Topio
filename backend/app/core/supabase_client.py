"""Lazy Supabase service-role client factory."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Optional

from app.core.config import get_settings


@lru_cache
def get_supabase_admin() -> Optional[Any]:
    """Return a service-role Supabase client, or None if not configured."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        return None
    from supabase import create_client

    return create_client(settings.supabase_url, settings.supabase_service_role_key)

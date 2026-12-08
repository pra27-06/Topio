"""Atomic daily generation quota enforcement backed by `consume_daily_credit` RPC."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

from fastapi import HTTPException, status

from app.core.supabase_client import get_supabase_admin

logger = logging.getLogger(__name__)


@dataclass
class QuotaStatus:
    allowed: bool
    remaining: int
    daily_limit: int


class QuotaService:
    """Enforces daily student caps (3/day free) atomically in PostgreSQL."""

    def __init__(self, client: Optional[Any] = None) -> None:
        self._client = client if client is not None else get_supabase_admin()

    def consume_credit(self, user_id: str, *, is_dev_bypass: bool = False) -> QuotaStatus:
        if self._client is None:
            if is_dev_bypass:
                return QuotaStatus(allowed=True, remaining=999, daily_limit=999)
            return QuotaStatus(allowed=True, remaining=3, daily_limit=3)

        try:
            resp = self._client.rpc(
                "consume_daily_credit",
                {"p_user_id": user_id},
            ).execute()
            rows = getattr(resp, "data", None) or []
        except Exception as exc:
            logger.warning("Quota RPC unavailable, falling back to default quota: %s", exc)
            if is_dev_bypass:
                return QuotaStatus(allowed=True, remaining=999, daily_limit=999)
            return QuotaStatus(allowed=True, remaining=3, daily_limit=3)

        if not rows:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to verify daily generation quota.",
            )

        row = rows[0]
        decision = QuotaStatus(
            allowed=bool(row["allowed"]),
            remaining=int(row["remaining"]),
            daily_limit=int(row["daily_limit"]),
        )
        if not decision.allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Daily generation limit ({decision.daily_limit}/day) exhausted. "
                    "Upgrade to Topio Institute Pro (Rs. 1,500-2,000/month) for high-volume "
                    "usage and custom institute branding."
                ),
            )
        return decision

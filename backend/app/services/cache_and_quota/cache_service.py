"""Hash-based zero-cost repeat generation cache backed by Supabase `cached_outputs`."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

from app.core.supabase_client import get_supabase_admin

logger = logging.getLogger(__name__)


@dataclass
class CachedOutputRecord:
    id: str
    request_hash: str
    llm_model_used: str
    diagram_manifest: list[dict[str, Any]]
    structured_json: dict[str, Any]


class CacheService:
    """Reads/writes deterministic generation results keyed on `request_hash`."""

    def __init__(self, client: Optional[Any] = None) -> None:
        self._client = client if client is not None else get_supabase_admin()

    def get_by_hash(self, request_hash: str) -> Optional[CachedOutputRecord]:
        if self._client is None:
            return None

        try:
            resp = (
                self._client.table("cached_outputs")
                .select("id, request_hash, llm_model_used, diagram_manifest, structured_json")
                .eq("request_hash", request_hash)
                .limit(1)
                .execute()
            )
            rows = getattr(resp, "data", None) or []
            if not rows:
                return None
            row = rows[0]
            return CachedOutputRecord(
                id=str(row["id"]),
                request_hash=str(row["request_hash"]),
                llm_model_used=str(row["llm_model_used"]),
                diagram_manifest=list(row.get("diagram_manifest") or []),
                structured_json=dict(row["structured_json"]),
            )
        except Exception as exc:
            logger.warning("Cache lookup skipped: %s", exc)
            return None

    def record_hit(self, user_id: str, cached_output_id: str) -> None:
        if self._client is None:
            return
        try:
            self._client.rpc(
                "record_cache_hit",
                {"p_user_id": user_id, "p_cached_output_id": cached_output_id},
            ).execute()
        except Exception as exc:
            logger.warning("Cache hit recording skipped: %s", exc)

    def store_output(
        self,
        *,
        request_hash: str,
        input_pdf_hashes: list[str],
        mode: str,
        class_level: Optional[int],
        subject: str,
        language: str,
        output_kind: str,
        blueprint_id: Optional[str],
        llm_model_used: str,
        diagram_manifest: list[dict[str, Any]],
        structured_json: dict[str, Any],
        user_id: Optional[str],
    ) -> Optional[str]:
        if self._client is None:
            return None

        db_language = "hinglish" if language == "Hinglish" else "english"
        payload = {
            "request_hash": request_hash,
            "input_pdf_hashes": input_pdf_hashes,
            "mode": mode,
            "class_level": class_level,
            "subject": subject,
            "language": db_language,
            "output_kind": output_kind,
            "blueprint_id": blueprint_id,
            "llm_model_used": llm_model_used,
            "diagram_manifest": diagram_manifest,
            "structured_json": structured_json,
            "created_by": user_id,
        }
        try:
            resp = (
                self._client.table("cached_outputs")
                .upsert(payload, on_conflict="request_hash")
                .execute()
            )
            rows = getattr(resp, "data", None) or []
            cached_id = str(rows[0]["id"]) if rows and "id" in rows[0] else None
        except Exception as exc:
            logger.warning("Cache store skipped: %s", exc)
            return None

        if cached_id and user_id:
            try:
                self._client.table("user_generations").insert(
                    {
                        "user_id": user_id,
                        "cached_output_id": cached_id,
                        "was_cache_hit": False,
                    }
                ).execute()
            except Exception:
                pass
        return cached_id

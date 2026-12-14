"""Hash-based cross-user Rs. 0 generation cache backed by process LRU + Supabase."""

from __future__ import annotations

from collections import OrderedDict
import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

from app.core.supabase_client import get_supabase_admin

logger = logging.getLogger(__name__)

_MEM_CACHE_MAX = 64
_SHARED_MEM_CACHE: OrderedDict[str, "CachedOutputRecord"] = OrderedDict()


@dataclass
class CachedOutputRecord:
    id: str
    request_hash: str
    llm_model_used: str
    diagram_manifest: list[dict[str, Any]]
    structured_json: dict[str, Any]


def _remember_record(rec: CachedOutputRecord) -> None:
    _SHARED_MEM_CACHE[rec.request_hash] = rec
    _SHARED_MEM_CACHE.move_to_end(rec.request_hash)
    while len(_SHARED_MEM_CACHE) > _MEM_CACHE_MAX:
        _SHARED_MEM_CACHE.popitem(last=False)


class CacheService:
    """Reads/writes deterministic generation results keyed on `request_hash` across all users."""

    def __init__(self, client: Optional[Any] = None) -> None:
        self._use_mem_cache = client is None
        self._client = client if client is not None else get_supabase_admin()

    def get_by_hash(self, request_hash: str) -> Optional[CachedOutputRecord]:
        if self._use_mem_cache and request_hash in _SHARED_MEM_CACHE:
            rec = _SHARED_MEM_CACHE[request_hash]
            _SHARED_MEM_CACHE.move_to_end(request_hash)
            return rec

        if self._client is None:
            return None

        # 1. Primary lookup in `cached_outputs`
        try:
            resp = (
                self._client.table("cached_outputs")
                .select("id, request_hash, llm_model_used, diagram_manifest, structured_json")
                .eq("request_hash", request_hash)
                .limit(1)
                .execute()
            )
            rows = getattr(resp, "data", None) or []
            if rows:
                row = rows[0]
                rec = CachedOutputRecord(
                    id=str(row["id"]),
                    request_hash=str(row["request_hash"]),
                    llm_model_used=str(row["llm_model_used"]),
                    diagram_manifest=list(row.get("diagram_manifest") or []),
                    structured_json=dict(row["structured_json"]),
                )
                if self._use_mem_cache:
                    _remember_record(rec)
                return rec
        except Exception as exc:
            logger.warning("Cache lookup skipped on cached_outputs: %s", exc)

        # 2. Cross-user shared fallback in `shared_study_library` (works for all 5 output kinds)
        try:
            resp2 = (
                self._client.table("shared_study_library")
                .select("id, content_hash, payload_json")
                .eq("content_hash", request_hash)
                .limit(1)
                .execute()
            )
            rows2 = getattr(resp2, "data", None) or []
            if rows2:
                row2 = rows2[0]
                pjson = row2.get("payload_json") or {}
                struct = pjson.get("structured_json")
                if isinstance(struct, dict):
                    rec = CachedOutputRecord(
                        id=str(row2["id"]),
                        request_hash=str(row2["content_hash"]),
                        llm_model_used=str(pjson.get("llm_model_used") or "gemini-3-flash-preview"),
                        diagram_manifest=list(pjson.get("diagram_manifest") or []),
                        structured_json=dict(struct),
                    )
                    if self._use_mem_cache:
                        _remember_record(rec)
                    return rec
        except Exception as exc:
            logger.debug("Shared study library lookup skipped: %s", exc)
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
        chapters: Optional[list[str]] = None,
        source_label: Optional[str] = None,
    ) -> Optional[str]:
        if self._use_mem_cache:
            _remember_record(
                CachedOutputRecord(
                    id=request_hash,
                    request_hash=request_hash,
                    llm_model_used=llm_model_used,
                    diagram_manifest=diagram_manifest,
                    structured_json=structured_json,
                )
            )

        if self._client is None:
            return None

        db_language = "hinglish" if language == "Hinglish" else "english"
        cached_id: Optional[str] = None

        # Only `cached_outputs` restricts output_kind enum to 4 v1 types; write if compatible
        if output_kind in ("school_notes", "college_notes", "cheat_sheet", "cbse_paper"):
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
                logger.warning("Cache store skipped on cached_outputs: %s", exc)

        # Also mirror into `shared_study_library` for cross-user Rs. 0 reuse across all 5 output kinds
        try:
            subj_key = re.sub(r"[^a-z0-9]+", "_", (subject or "").lower()).strip("_") or "general"
            shared_resp = (
                self._client.table("shared_study_library")
                .upsert(
                    {
                        "output_kind": output_kind,
                        "class_level": class_level,
                        "subject": subject,
                        "subject_key": subj_key,
                        "chapter_names": list(chapters or []),
                        "difficulty": "Standard",
                        "language": language,
                        "source_label": (source_label or "").strip() or "Topio Shared Cache",
                        "payload_json": {
                            "llm_model_used": llm_model_used,
                            "diagram_manifest": diagram_manifest,
                            "structured_json": structured_json,
                        },
                        "hardness_score": 0,
                        "content_hash": request_hash,
                    },
                    on_conflict="content_hash",
                )
                .execute()
            )
            if not cached_id:
                srows = getattr(shared_resp, "data", None) or []
                cached_id = str(srows[0]["id"]) if srows and "id" in srows[0] else None
        except Exception as exc:
            logger.debug("Shared library cache mirror skipped: %s", exc)

        if cached_id and user_id and output_kind != "assignment_solutions":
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

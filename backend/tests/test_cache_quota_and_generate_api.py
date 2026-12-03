from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from types import SimpleNamespace

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.v1.generate import (
    get_cache_service,
    get_export_service,
    get_llm_router,
    get_quota_service,
)
from app.services.renderers.export_service import ExportArtifacts
from app.core.auth import AuthenticatedUser, get_current_user, verify_hs256_jwt
from app.core.hashing import compute_request_hash
from app.main import app
from app.schemas.cbse_paper import CbseQuestionPaperDocument
from app.schemas.common import LLMModelName
from app.services.cache_and_quota.cache_service import CachedOutputRecord
from app.services.cache_and_quota.quota_service import QuotaService, QuotaStatus
from tests.test_schemas_and_prompts import _build_valid_40m_cbse_paper


def _make_hs256_jwt(payload: dict, secret: str) -> str:
    def _b64(obj: dict) -> str:
        raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    h = _b64({"alg": "HS256", "typ": "JWT"})
    p = _b64(payload)
    sig = hmac.new(secret.encode("utf-8"), f"{h}.{p}".encode("ascii"), hashlib.sha256).digest()
    s = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"{h}.{p}.{s}"


def test_hs256_jwt_verification():
    secret = "super-secret-jwt-key"
    token = _make_hs256_jwt(
        {"sub": "user-123", "email": "student@topio.in", "exp": time.time() + 300},
        secret,
    )
    claims = verify_hs256_jwt(token, secret)
    assert claims["sub"] == "user-123"


def test_request_hash_is_order_independent_and_cheatsheet_locks_english():
    h1 = compute_request_hash(
        input_pdf_hashes=["bbb", "aaa"],
        mode="school_cbse",
        class_level=10,
        subject="Science",
        language="Hinglish",
        output_kind="cheat_sheet",
    )
    h2 = compute_request_hash(
        input_pdf_hashes=["aaa", "bbb"],
        mode="school_cbse",
        class_level=10,
        subject="science",
        language="Formal English",
        output_kind="cheat_sheet",
    )
    assert h1 == h2


def test_quota_service_raises_429_when_exhausted():
    class _FakeSupabaseRpc:
        def __init__(self, allowed: bool) -> None:
            self._allowed = allowed

        def rpc(self, name: str, params: dict):
            assert name == "consume_daily_credit"
            return SimpleNamespace(
                execute=lambda: SimpleNamespace(
                    data=[{"allowed": self._allowed, "remaining": 0 if not self._allowed else 2, "daily_limit": 3}]
                )
            )

    ok = QuotaService(client=_FakeSupabaseRpc(allowed=True)).consume_credit("u1")
    assert ok.allowed is True and ok.remaining == 2

    try:
        QuotaService(client=_FakeSupabaseRpc(allowed=False)).consume_credit("u1")
        assert False, "Expected HTTPException 429"
    except HTTPException as exc:
        assert exc.status_code == 429


def test_generate_endpoint_cache_hit_vs_miss_and_blueprints():
    sample_paper = _build_valid_40m_cbse_paper()

    class _FakeCache:
        def __init__(self, hit: CachedOutputRecord | None) -> None:
            self.hit = hit
            self.hits_recorded = 0
            self.stored = 0

        def get_by_hash(self, request_hash: str):
            return self.hit

        def record_hit(self, user_id: str, cached_output_id: str):
            self.hits_recorded += 1

        def store_output(self, **kwargs):
            self.stored += 1
            return "cache-row-1"

    class _CountingQuota:
        def __init__(self) -> None:
            self.calls = 0

        def consume_credit(self, user_id: str, *, is_dev_bypass: bool = False):
            self.calls += 1
            return QuotaStatus(allowed=True, remaining=2, daily_limit=3)

    class _CountingRouter:
        def __init__(self) -> None:
            self.calls = 0

        async def generate(self, req):
            self.calls += 1
            return CbseQuestionPaperDocument.model_validate(sample_paper), LLMModelName.GEMINI_2_5_FLASH

    req_body = {
        "mode": "school_cbse",
        "class_level": 10,
        "subject": "Science",
        "language": "Formal English",
        "output_kind": "cbse_paper",
        "total_marks": 40,
        "difficulty": "Board-Level",
        "input_pdf_hashes": ["hash_a"],
        "chapters": [{"name": "Light", "content": "Mirror formula"}],
    }

    try:
        # 1. Cache HIT -> 0 credits consumed, 0 LLM calls
        hit_cache = _FakeCache(
            CachedOutputRecord(
                id="cached-1",
                request_hash="abc",
                llm_model_used="gemini-2.5-flash",
                diagram_manifest=[],
                structured_json=sample_paper,
            )
        )
        quota_spy = _CountingQuota()
        router_spy = _CountingRouter()

        class _FakeExportService:
            async def render_exports(self, **kwargs):
                return ExportArtifacts(
                    job_id="0123456789abcdef",
                    pdf_url="/v1/exports/0123456789abcdef/pdf",
                )

        app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
            user_id="u-1", email="a@b.com"
        )
        app.dependency_overrides[get_cache_service] = lambda: hit_cache
        app.dependency_overrides[get_quota_service] = lambda: quota_spy
        app.dependency_overrides[get_llm_router] = lambda: router_spy
        app.dependency_overrides[get_export_service] = lambda: _FakeExportService()

        client = TestClient(app)
        resp_hit = client.post("/v1/generate", json=req_body)
        assert resp_hit.status_code == 200, resp_hit.text
        assert resp_hit.json()["cache_hit"] is True
        assert hit_cache.hits_recorded == 1
        assert quota_spy.calls == 0
        assert router_spy.calls == 0

        # 2. Cache MISS -> 1 credit consumed, 1 LLM call, output cached
        miss_cache = _FakeCache(None)
        app.dependency_overrides[get_cache_service] = lambda: miss_cache
        resp_miss = client.post("/v1/generate", json=req_body)
        assert resp_miss.status_code == 200, resp_miss.text
        data_miss = resp_miss.json()
        assert data_miss["cache_hit"] is False
        assert data_miss["quota_remaining"] == 2
        assert quota_spy.calls == 1
        assert router_spy.calls == 1
        assert miss_cache.stored == 1

        # 3. Blueprints endpoint
        bp_resp = client.get("/v1/cbse/blueprints")
        assert bp_resp.status_code == 200
        marks = {b["total_marks"] for b in bp_resp.json()["standard_blueprints"]}
        assert marks == {40, 80}

        # 4. Account quota endpoint
        quota_resp = client.get("/v1/me/quota")
        assert quota_resp.status_code == 200
        assert quota_resp.json()["daily_limit"] == 3
    finally:
        app.dependency_overrides.clear()


def test_college_written_syllabus_allows_test_paper_generation():
    from app.schemas.generation import GenerateRequest
    from app.services.llm.router import LLMRouter, RouterRequest

    req = GenerateRequest.model_validate(
        {
            "mode": "college_ug",
            "class_level": None,
            "subject": "Operating Systems",
            "language": "Formal English",
            "output_kind": "cbse_paper",
            "total_marks": 40,
            "difficulty": "Board-Level",
            "input_pdf_hashes": ["syllabus_os_unit1"],
            "chapters": [
                {
                    "name": "Unit 1: Process Scheduling",
                    "content": "FCFS, SJF, Round Robin, Priority Scheduling, Producer-Consumer Deadlocks.",
                }
            ],
            "ingestion_diagrams": [],
        }
    )
    assert req.mode.value == "college_ug"
    assert req.output_kind.value == "cbse_paper"

    captured: dict = {}

    class _FakeGemini:
        async def generate_cbse_paper(self, **kwargs):
            captured.update(kwargs)
            return CbseQuestionPaperDocument.model_validate(_build_valid_40m_cbse_paper())

    import asyncio

    router = LLMRouter(gemini_client=_FakeGemini())
    router_req = RouterRequest(
        output_kind=req.output_kind,
        class_level=req.class_level,
        class_band="college",
        subject=req.subject,
        language=req.language.value,
        chapters=[{"name": ch.name, "content": ch.content} for ch in req.chapters],
        combined_text=req.chapters[0].content,
        available_pdf_diagrams=[],
        total_marks=req.total_marks,
        difficulty=req.difficulty,
    )
    doc, _ = asyncio.run(router.generate(router_req))
    assert doc.doc_type == "cbse_paper"
    assert captured["class_level"] == "College / University (UG)"

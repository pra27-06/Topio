from __future__ import annotations

import tempfile
import time
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.v1 import auth as auth_module
from app.core.auth import get_app_jwt_secret, verify_hs256_jwt
from app.main import app


class _MockResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict:
        return self._payload


def test_google_auth_issues_jwt_and_preserves_role(tmp_path: Path) -> None:
    store = tmp_path / "users.json"

    async def fake_get(self, url: str, params: dict | None = None, **kwargs):  # type: ignore[no-untyped-def]
        assert "tokeninfo" in url
        return _MockResponse(
            200,
            {
                "email": "Riya.Sharma@gmail.com",
                "email_verified": "true",
                "name": "Riya Sharma",
                "aud": "test-google-client-id",
                "exp": str(int(time.time()) + 3600),
            },
        )

    with (
        patch.object(auth_module, "_USERS_STORE_PATH", store),
        patch("httpx.AsyncClient.get", new=fake_get),
    ):
        client = TestClient(app)
        resp = client.post(
            "/v1/auth/google",
            json={"id_token": "x" * 30, "role": "teacher"},
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["email"] == "riya.sharma@gmail.com"
        assert data["full_name"] == "Riya Sharma"
        assert data["role"] == "teacher"
        claims = verify_hs256_jwt(data["access_token"], get_app_jwt_secret())
        assert claims["account_role"] == "teacher"
        assert claims["role"] == "institute_admin"


def test_google_auth_rejects_unverified_email(tmp_path: Path) -> None:
    store = tmp_path / "users.json"

    async def fake_get(self, url: str, params: dict | None = None, **kwargs):  # type: ignore[no-untyped-def]
        return _MockResponse(
            200,
            {
                "email": "user@example.com",
                "email_verified": "false",
                "exp": str(int(time.time()) + 3600),
            },
        )

    with (
        patch.object(auth_module, "_USERS_STORE_PATH", store),
        patch("httpx.AsyncClient.get", new=fake_get),
    ):
        client = TestClient(app)
        resp = client.post(
            "/v1/auth/google",
            json={"id_token": "y" * 30, "role": "student"},
        )
        assert resp.status_code == 401

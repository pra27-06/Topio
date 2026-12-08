from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.api.v1.chat import get_doubt_llm_client
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings
from app.main import app


class _StubDoubtClient:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def answer_doubt_chat(
        self,
        *,
        system_instruction: str,
        prompt_text: str,
        image_bytes: bytes | None = None,
        image_mime_type: str | None = None,
    ) -> tuple[str, str]:
        self.calls.append(
            {
                "system_instruction": system_instruction,
                "prompt_text": prompt_text,
                "has_image": bool(image_bytes),
                "image_mime": image_mime_type,
            }
        )
        return (
            "### Quick Answer\nDekho, **polymorphism** ka matlab hai one interface, multiple forms:\n```cpp\nclass Base { public: virtual void show() {} };\n```",
            "gemini-3-flash-preview",
        )


def test_doubt_chat_requires_authentication() -> None:
    app.dependency_overrides.clear()
    prod_settings = Settings(dev_bypass_auth=False)
    with patch("app.core.auth.get_settings", return_value=prod_settings):
        client = TestClient(app)
        resp = client.post(
            "/v1/chat/ask",
            json={"messages": [{"role": "user", "content": "What is polymorphism?"}]},
        )
        assert resp.status_code == 401


def test_doubt_chat_uses_study_context_and_returns_markdown() -> None:
    stub = _StubDoubtClient()
    app.dependency_overrides[get_current_user] = lambda: AuthenticatedUser(
        user_id="student-1", email="s@topio.in", role="student"
    )
    app.dependency_overrides[get_doubt_llm_client] = lambda: stub
    try:
        client = TestClient(app)
        resp = client.post(
            "/v1/chat/ask",
            json={
                "messages": [{"role": "user", "content": "Explain virtual functions simply"}],
                "language": "Hinglish",
                "subject": "OOPS",
                "mode": "college_ug",
                "study_context": "Unit 3: Virtual Functions & Runtime Polymorphism in C++",
            },
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert "polymorphism" in data["reply_markdown"].lower()
        assert data["model_used"] == "gemini-3-flash-preview"
        assert len(stub.calls) == 1
        assert "Virtual Functions & Runtime Polymorphism" in stub.calls[0]["prompt_text"]
        assert "<language_mode>Hinglish</language_mode>" in stub.calls[0]["prompt_text"]
    finally:
        app.dependency_overrides.clear()

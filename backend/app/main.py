from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _ensure_backend_env_file() -> None:
    backend_root = Path(__file__).resolve().parents[1]
    env_path = backend_root / ".env"
    example_path = backend_root / ".env.example"
    if not env_path.exists() and example_path.exists():
        content = example_path.read_text(encoding="utf-8").rstrip("\r\n") + "\n"
        env_path.write_text(content, encoding="utf-8")
    elif env_path.exists():
        existing = env_path.read_text(encoding="utf-8")
        if existing and not existing.endswith("\n"):
            env_path.write_text(existing + "\n", encoding="utf-8")


_ensure_backend_env_file()
settings = get_settings()

_DEFAULT_DEV_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:3001",
]
_allowed_origins = list(dict.fromkeys([*_DEFAULT_DEV_ORIGINS, settings.frontend_origin]))

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Topio AI-Powered EdTech SaaS Engine",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {type(exc).__name__}: {exc}"},
    )


app.include_router(api_router, prefix="/v1")


@app.api_route("/", methods=["GET", "HEAD"])
@app.api_route("/health", methods=["GET", "HEAD"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "topio-backend"}

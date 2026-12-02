"""Supabase JWT Bearer authentication with DEV_BYPASS_AUTH support for local testing."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from app.core.config import get_settings
from app.core.supabase_client import get_supabase_admin

_bearer_scheme = HTTPBearer(auto_error=False)


class AuthenticatedUser(BaseModel):
    user_id: str
    email: str = ""
    role: str = "student"
    is_dev_bypass: bool = False


def _b64url_decode(segment: str) -> bytes:
    padded = segment + "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def verify_hs256_jwt(token: str, secret: str) -> dict[str, Any]:
    """Verify a Supabase HS256 JWT token signature and expiration."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed JWT token.")

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64))
        payload = json.loads(_b64url_decode(payload_b64))
        provided_sig = _b64url_decode(sig_b64)
    except Exception as exc:
        raise ValueError(f"Invalid JWT encoding: {exc}") from exc

    if header.get("alg") != "HS256":
        raise ValueError(f"Unsupported JWT algorithm: {header.get('alg')}")

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        raise ValueError("Invalid JWT signature.")

    exp = payload.get("exp")
    if exp is not None and float(exp) < time.time():
        raise ValueError("JWT token has expired.")

    if not payload.get("sub"):
        raise ValueError("JWT token missing subject ('sub') claim.")

    return payload


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedUser:
    """FastAPI dependency resolving the authenticated Supabase user."""
    settings = get_settings()

    if settings.dev_bypass_auth and credentials is None:
        return AuthenticatedUser(
            user_id=settings.dev_bypass_user_id,
            email=settings.dev_bypass_user_email,
            role="institute_admin",
            is_dev_bypass=True,
        )

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    if settings.supabase_jwt_secret:
        try:
            claims = verify_hs256_jwt(token, settings.supabase_jwt_secret)
            return AuthenticatedUser(
                user_id=str(claims["sub"]),
                email=str(claims.get("email", "")),
                role=str(claims.get("role", "student")),
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(exc),
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

    # Fallback: verify via Supabase Auth API when JWT secret isn't set locally
    sb = get_supabase_admin()
    if sb is not None:
        try:
            user_resp = sb.auth.get_user(token)
            user = getattr(user_resp, "user", None)
            if user is not None:
                return AuthenticatedUser(
                    user_id=str(user.id),
                    email=str(getattr(user, "email", "") or ""),
                    role="student",
                )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Supabase token verification failed: {exc}",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

    if settings.dev_bypass_auth:
        return AuthenticatedUser(
            user_id=settings.dev_bypass_user_id,
            email=settings.dev_bypass_user_email,
            role="institute_admin",
            is_dev_bypass=True,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication is not configured on the server.",
        headers={"WWW-Authenticate": "Bearer"},
    )

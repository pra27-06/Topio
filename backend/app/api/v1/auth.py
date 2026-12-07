"""Account signup & login endpoints (/v1/auth/signup, /v1/auth/login) issuing HS256 JWT tokens."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.core.auth import get_app_jwt_secret, sign_hs256_jwt
from app.core.config import get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

_USERS_LOCK = threading.Lock()
_USERS_STORE_PATH = Path(tempfile.gettempdir()) / "topio_auth_users_v1.json"
_TOKEN_TTL_SECONDS = 7 * 24 * 3600


class SignUpRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(default="", max_length=120)
    role: Literal["student", "teacher"] = "student"


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=4, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)


class GoogleAuthRequest(BaseModel):
    id_token: str = Field(..., min_length=20, max_length=4096)
    role: Literal["student", "teacher"] = "student"


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    full_name: str
    role: Literal["student", "teacher"]


def _hash_password(password: str, salt_hex: str | None = None) -> str:
    salt = bytes.fromhex(salt_hex) if salt_hex else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return f"{salt.hex()}${digest.hex()}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    actual = _hash_password(password, salt_hex).split("$", 1)[1]
    return hmac.compare_digest(actual, expected_hex)


def _load_users() -> dict[str, dict]:
    if not _USERS_STORE_PATH.exists():
        return {}
    try:
        data = json.loads(_USERS_STORE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_users(users: dict[str, dict]) -> None:
    _USERS_STORE_PATH.write_text(json.dumps(users, indent=2), encoding="utf-8")


def _issue_token(user: dict) -> AuthTokenResponse:
    now = int(time.time())
    payload = {
        "iss": "topio",
        "sub": user["user_id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": "institute_admin" if user["role"] == "teacher" else "student",
        "account_role": user["role"],
        "iat": now,
        "exp": now + _TOKEN_TTL_SECONDS,
    }
    token = sign_hs256_jwt(payload, get_app_jwt_secret())
    return AuthTokenResponse(
        access_token=token,
        user_id=user["user_id"],
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
    )


@router.post("/signup", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def signup(req: SignUpRequest) -> AuthTokenResponse:
    norm_email = req.email.strip().lower()
    if "@" not in norm_email or "." not in norm_email.split("@", 1)[-1]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid email address.",
        )

    clean_name = req.full_name.strip() or ("Teacher Studio" if req.role == "teacher" else "Student Learner")
    with _USERS_LOCK:
        users = _load_users()
        if norm_email in users:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Please Log In instead.",
            )
        user_record = {
            "user_id": str(uuid.uuid4()),
            "email": norm_email,
            "full_name": clean_name,
            "role": req.role,
            "password_hash": _hash_password(req.password),
        }
        users[norm_email] = user_record
        _save_users(users)
    return _issue_token(user_record)


@router.post("/login", response_model=AuthTokenResponse, status_code=status.HTTP_200_OK)
def login(req: LoginRequest) -> AuthTokenResponse:
    norm_email = req.email.strip().lower()
    with _USERS_LOCK:
        users = _load_users()
        user_record = users.get(norm_email)

    if not user_record or not _verify_password(req.password, user_record.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. If you do not have an account yet, click Create Account.",
        )
    return _issue_token(user_record)


@router.post("/google", response_model=AuthTokenResponse, status_code=status.HTTP_200_OK)
async def google_login(req: GoogleAuthRequest) -> AuthTokenResponse:
    """Verify a signed Google ID token and issue a Topio HS256 session JWT."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": req.id_token},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Unable to reach Google verification service: {exc}",
        ) from exc

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired Google credential.",
        )

    info = resp.json()
    email_verified = info.get("email_verified") in (True, "true", "True")
    norm_email = str(info.get("email", "")).strip().lower()
    if not email_verified or not norm_email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google account must have a verified email address.",
        )

    settings = get_settings()
    if settings.google_client_id and str(info.get("aud", "")) != settings.google_client_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google token audience does not match this Topio app.",
        )

    try:
        if float(info.get("exp", 0)) < time.time():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google session expired. Please try again.",
            )
    except (TypeError, ValueError):
        pass

    google_name = str(info.get("name", "")).strip()
    fallback_name = "Teacher Studio" if req.role == "teacher" else "Student Learner"

    with _USERS_LOCK:
        users = _load_users()
        existing = users.get(norm_email)
        if existing:
            if not existing.get("full_name") and google_name:
                existing["full_name"] = google_name
            user_record = existing
        else:
            user_record = {
                "user_id": str(uuid.uuid4()),
                "email": norm_email,
                "full_name": google_name or fallback_name,
                "role": req.role,
                "auth_provider": "google",
                "password_hash": "",
            }
            users[norm_email] = user_record
        _save_users(users)

    return _issue_token(user_record)

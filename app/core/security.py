from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import uuid4

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import get_settings

settings = get_settings()

password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash("dummy-password-never-used")


TokenType = Literal["access", "refresh"]


def hash_password(plain_password: str) -> str:
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str | None) -> bool:
    if not hashed_password:
        return False

    try:
        return password_hash.verify(plain_password, hashed_password)
    except Exception:
        # Malformed stored hashes fail closed as an invalid credential.
        return False


def get_access_token_expire_seconds() -> int:
    return settings.access_token_expire_minutes * 60


def get_refresh_token_expire_seconds() -> int:
    return settings.refresh_token_expire_days * 24 * 60 * 60


def _utc_now() -> datetime:
    return datetime.now(UTC)


def create_access_token(
    *,
    user_id: str,
    handle: str | None = None,
) -> tuple[str, str, datetime]:
    now = _utc_now()
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    jti = str(uuid4())

    payload: dict[str, Any] = {
        "sub": user_id,
        "type": "access",
        "jti": jti,
        "iat": now,
        "exp": expires_at,
    }

    if handle:
        payload["handle"] = handle

    token = jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    return token, jti, expires_at


def create_refresh_token(
    *,
    user_id: str,
    family_id: str | None = None,
) -> tuple[str, str, str, datetime]:
    now = _utc_now()
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)

    jti = str(uuid4())
    # Keep a caller-supplied family id across rotations so reuse detection can
    # revoke every descendant of the original login.
    token_family_id = family_id or str(uuid4())

    payload: dict[str, Any] = {
        "sub": user_id,
        "type": "refresh",
        "jti": jti,
        "familyId": token_family_id,
        "iat": now,
        "exp": expires_at,
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    return token, jti, token_family_id, expires_at


def decode_token(
    token: str,
    *,
    expected_type: TokenType,
) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except InvalidTokenError:
        raise

    if payload.get("type") != expected_type:
        raise InvalidTokenError("Invalid token type.")

    subject = payload.get("sub")
    jti = payload.get("jti")

    if not isinstance(subject, str) or not subject:
        raise InvalidTokenError("Invalid token subject.")

    if not isinstance(jti, str) or not jti:
        raise InvalidTokenError("Invalid token identifier.")

    return payload


def hash_refresh_token(refresh_token: str) -> str:
    # A database-only leak does not reveal a replayable refresh token.
    return hmac.new(
        settings.jwt_secret.encode("utf-8"),
        refresh_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

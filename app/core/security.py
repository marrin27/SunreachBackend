from __future__ import annotations

"""Security utilities for password hashing and JWT token handling."""

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import get_settings


settings = get_settings()

password_hash = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hash.hash("dummy-password-never-used")


def _get_setting_value(*names: str, default: Any = None) -> Any:
    for name in names:
        value = getattr(settings, name, None)

        if value is not None:
            return value

    return default


def get_jwt_secret_key() -> str:
    """Return the secret key used to sign JWT access tokens."""
    secret_key = _get_setting_value(
        "jwt_secret_key",
    )

    if not secret_key:
        raise RuntimeError("JWT_SECRET_KEY is not configured.")

    if hasattr(secret_key, "get_secret_value"):
        return str(secret_key.get_secret_value())

    return str(secret_key)


def get_jwt_algorithm() -> str:
    """Return the JWT signing algorithm configured for the application."""
    return str(_get_setting_value("jwt_algorithm", default="HS256"))


def get_access_token_expire_minutes() -> int:
    """Return the configured expiration time for access tokens in minutes."""
    value = _get_setting_value(
        "access_token_expire_minutes",
        default=60,
    )

    return int(value)


def get_access_token_expire_seconds() -> int:
    """Return the configured access token expiration time in seconds."""
    return get_access_token_expire_minutes() * 60


def hash_password(plain_password: str) -> str:
    """Hash a plain password using the configured password hashing scheme."""
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str | None) -> bool:
    """Verify a plain password against a stored hashed password."""
    if not hashed_password:
        return False

    try:
        return password_hash.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(
    *,
    user_id: str,
    handle: str | None = None,
) -> str:
    """Create a signed JWT access token for the authenticated user."""
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=get_access_token_expire_minutes())

    payload: dict[str, Any] = {
        "sub": user_id,
        "type": "access",
        "iat": now,
        "exp": expires_at,
    }

    if handle:
        payload["handle"] = handle

    return jwt.encode(
        payload,
        get_jwt_secret_key(),
        algorithm=get_jwt_algorithm(),
    )


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            get_jwt_secret_key(),
            algorithms=[get_jwt_algorithm()],
        )
    except InvalidTokenError:
        raise

    return payload

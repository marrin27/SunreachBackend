from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError

from app.core.security import decode_token
from app.dependencies.services import get_users_repository
from app.mappers.user_mapper import build_public_user_profile
from app.models.user import PublicUserProfile
from app.repositories.users_repository import UsersRepository

"""Authentication dependency providers for verifying bearer tokens and users."""

bearer_scheme = HTTPBearer(auto_error=False)


def _credentials_exception() -> HTTPException:
    """Return a generic HTTPException for credential validation failures."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


async def get_current_user_document(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    users_repository: UsersRepository = Depends(get_users_repository),
) -> dict[str, Any]:
    if credentials is None:
        raise _credentials_exception()

    if credentials.scheme.lower() != "bearer":
        raise _credentials_exception()

    try:
        payload = decode_token(
            credentials.credentials,
            expected_type="access",
        )
    except InvalidTokenError as err:
        raise _credentials_exception() from err

    user_id = payload["sub"]

    user_doc = await users_repository.find_by_id(user_id)

    if user_doc is None:
        raise _credentials_exception()

    if not user_doc.get("isActive", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled.",
        )

    return user_doc


async def get_optional_current_user_document(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    users_repository: UsersRepository = Depends(get_users_repository),
) -> dict[str, Any] | None:
    """Return the current user document when a valid bearer token is present."""
    if credentials is None:
        return None

    if credentials.scheme.lower() != "bearer":
        return None

    try:
        payload = decode_token(
            credentials.credentials,
            expected_type="access",
        )
    except InvalidTokenError:
        # Optional authentication must not turn a public read into a 401.
        return None

    user_doc = await users_repository.find_by_id(payload["sub"])

    if user_doc is None or not user_doc.get("isActive", True):
        return None

    return user_doc


async def get_current_public_user(
    current_user_doc: dict[str, Any] = Depends(get_current_user_document),
) -> PublicUserProfile:
    return build_public_user_profile(current_user_doc)

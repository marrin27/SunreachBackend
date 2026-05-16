from __future__ import annotations

"""Authentication dependency providers for verifying bearer tokens and users."""

from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError

from app.core.security import decode_access_token
from app.dependencies.services import get_users_repository
from app.mappers.user_mapper import build_public_user_profile
from app.models.user import PublicUserProfile
from app.repositories.users_repository import UsersRepository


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
    """Validate bearer token credentials and return the authenticated user document."""
    if credentials is None:
        raise _credentials_exception()

    if credentials.scheme.lower() != "bearer":
        raise _credentials_exception()

    try:
        payload = decode_access_token(credentials.credentials)
    except InvalidTokenError:
        raise _credentials_exception()

    if payload.get("type") != "access":
        raise _credentials_exception()

    user_id = payload.get("sub")

    if not isinstance(user_id, str) or not user_id:
        raise _credentials_exception()

    user_doc = await users_repository.find_by_id(user_id)

    if user_doc is None:
        raise _credentials_exception()

    if not user_doc.get("isActive", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The account is disabled.",
        )

    return user_doc


async def get_current_public_user(
    current_user_doc: dict[str, Any] = Depends(get_current_user_document),
) -> PublicUserProfile:
    return build_public_user_profile(current_user_doc)
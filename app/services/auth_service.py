from __future__ import annotations

"""Authentication service layer for validating users and issuing access tokens."""

from typing import Any

from fastapi import HTTPException, status

from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    get_access_token_expire_seconds,
    verify_password,
)
from app.mappers.user_mapper import build_public_user_profile
from app.models.auth import LoginRequest, LoginResponse
from app.repositories.users_repository import UsersRepository


class AuthService:
    """Service responsible for authenticating users with email or handle."""

    def __init__(self, users_repository: UsersRepository) -> None:
        self.users_repository = users_repository

    async def login(self, payload: LoginRequest) -> LoginResponse:
        """Validate credentials and return an access token with public user profile."""
        user_doc = await self.users_repository.find_by_identifier(payload.identifier)

        if user_doc is None:
            verify_password(payload.password, DUMMY_PASSWORD_HASH)
            raise self._invalid_credentials_exception()

        stored_hash = self._get_password_hash(user_doc)

        if not verify_password(payload.password, stored_hash):
            raise self._invalid_credentials_exception()

        if not user_doc.get("isActive", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="The account is disabled.",
            )

        access_token = create_access_token(
            user_id=str(user_doc["_id"]),
            handle=user_doc.get("handle"),
        )

        return LoginResponse(
            accessToken=access_token,
            expiresIn=get_access_token_expire_seconds(),
            user=build_public_user_profile(user_doc),
        )

    @staticmethod
    def _get_password_hash(user_doc: dict[str, Any]) -> str | None:
        """Extract the password hash from a user document using common key names."""
        return (
            user_doc.get("passwordHash")
            or user_doc.get("password_hash")
            or user_doc.get("hashedPassword")
            or user_doc.get("hashed_password")
        )

    @staticmethod
    def _invalid_credentials_exception() -> HTTPException:
        """Create a standardized HTTPException for invalid login attempts."""
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )
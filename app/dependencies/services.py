from __future__ import annotations

from typing import Any

from fastapi import Depends

from app.dependencies.mongodb import (
    get_refresh_tokens_collection,
    get_users_collection,
)
from app.repositories.refresh_tokens_repository import RefreshTokensRepository
from app.repositories.users_repository import UsersRepository
from app.services.auth_service import AuthService


def get_users_repository(
    users_collection: Any = Depends(get_users_collection),
) -> UsersRepository:
    return UsersRepository(users_collection)


def get_refresh_tokens_repository(
    refresh_tokens_collection: Any = Depends(get_refresh_tokens_collection),
) -> RefreshTokensRepository:
    return RefreshTokensRepository(refresh_tokens_collection)


def get_auth_service(
    users_repository: UsersRepository = Depends(get_users_repository),
    refresh_tokens_repository: RefreshTokensRepository = Depends(
        get_refresh_tokens_repository
    ),
) -> AuthService:
    return AuthService(
        users_repository=users_repository,
        refresh_tokens_repository=refresh_tokens_repository,
    )
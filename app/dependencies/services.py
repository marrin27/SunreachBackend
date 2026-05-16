from __future__ import annotations

from typing import Any

from fastapi import Depends

from app.dependencies.mongodb import get_users_collection
from app.repositories.users_repository import UsersRepository
from app.services.auth_service import AuthService


def get_users_repository(
    users_collection: Any = Depends(get_users_collection),
) -> UsersRepository:
    """Provide a UsersRepository instance wired to the MongoDB collection."""
    return UsersRepository(users_collection)


def get_auth_service(
    users_repository: UsersRepository = Depends(get_users_repository),
) -> AuthService:
    """Provide an AuthService instance with repository dependencies injected."""
    return AuthService(users_repository)
"""User profile and followed-user endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_user_service
from app.models.user import UserDetailResponse, UserListResponse
from app.services.user_service import UserService


router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "",
    response_model=UserListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_users(
    current_user: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> UserListResponse:
    """Return users followed by the authenticated user."""
    return await user_service.list_followed_users(current_user=current_user)


@router.get(
    "/{user_id}",
    response_model=UserDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_user(
    user_id: str,
    _: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> UserDetailResponse:
    """Return a public user profile with its latest published news."""
    return await user_service.get_user(user_id=user_id)

"""User profile and followed-user endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user_document, get_optional_current_user_document
from app.dependencies.services import get_feed_service, get_user_service
from app.models.feed import FeedEntityType, FeedResponse
from app.models.user import UserDetailResponse, UserListResponse
from app.services.feed_service import FeedService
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
    "/by-handle/{handle}",
    response_model=UserDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_user_by_handle(
    handle: str,
    _: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> UserDetailResponse:
    """Return a public user profile with its latest published news, resolved by handle."""
    return await user_service.get_user_by_handle(handle=handle)

@router.get(
    "/{userId}/feeds",
    response_model=FeedResponse,
    status_code=status.HTTP_200_OK,
)
async def list_user_feeds(
    userId: str,
    types: Annotated[
        list[FeedEntityType] | None,
        Query(description="Return types. Repeatable: types=news&types=opinion."),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict | None = Depends(get_optional_current_user_document),
    feed_service: FeedService = Depends(get_feed_service),
) -> FeedResponse:
    """Return visible feeds published in a user's profile container."""
    return await feed_service.list_user_feeds(
        user_id=userId,
        current_user=current_user,
        types=types,
        limit=limit,
        cursor=cursor,
    )


@router.get(
    "/{userId}",
    response_model=UserDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_user(
    userId: str,
    _: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> UserDetailResponse:
    """Return a public user profile with its latest published news."""
    return await user_service.get_user(user_id=userId)

"""User profile and followed-user endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import (
    get_current_user_document,
    get_optional_current_user_document,
)
from app.dependencies.services import (
    get_list_service,
    get_post_service,
    get_user_service,
)
from app.models.list import ListPageResponse
from app.models.post import PostEntityType, PostResponse
from app.models.user import (
    FeaturedSourcePage,
    FollowedUserSummaryList,
    UserDetailResponse,
    UserListResponse,
)
from app.services.list_service import ListService
from app.services.post_service import PostService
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
    "/following",
    response_model=FollowedUserSummaryList,
    status_code=status.HTTP_200_OK,
)
async def list_following(
    current_user: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> FollowedUserSummaryList:
    """Return the followed users with only id, handle, displayName and avatarUrl.

    Lightweight alternative to `GET /users` for avatar bars and filters.
    """
    return await user_service.list_followed_user_summaries(current_user=current_user)


@router.get(
    "/discover",
    response_model=FeaturedSourcePage,
    status_code=status.HTTP_200_OK,
)
async def discover_users(
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> FeaturedSourcePage:
    """Return active users the authenticated user does not follow yet."""
    return await user_service.discover_users(
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )


@router.get(
    "/{userId}/posts",
    response_model=PostResponse,
    status_code=status.HTTP_200_OK,
)
async def list_user_posts(
    userId: str,
    types: Annotated[
        list[PostEntityType] | None,
        Query(description="Return types. Repeatable: types=news&types=opinion."),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict | None = Depends(get_optional_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostResponse:
    """Return visible posts published in a user's profile container.

    Accepts either a backend user id (Mongo ObjectId) or a public handle.
    """
    return await post_service.list_user_posts(
        user_id=userId,
        current_user=current_user,
        types=types,
        limit=limit,
        cursor=cursor,
    )


@router.get(
    "/{identifier}",
    response_model=UserDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_user(
    identifier: str,
    _: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> UserDetailResponse:
    """Return a public user profile with its latest published news.

    Accepts either a backend user id (Mongo ObjectId) or a public handle.
    """
    return await user_service.get_user(identifier=identifier)


@router.get(
    "/{userId}/lists",
    response_model=ListPageResponse,
    status_code=status.HTTP_200_OK,
)
async def list_user_public_lists(
    userId: str,
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> dict:
    """Return the public lists created by a user.

    Accepts either a backend user id (Mongo ObjectId) or a public handle.
    """
    return await list_service.list_public_lists_by_user(userId)

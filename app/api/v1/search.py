"""Search endpoints for people and news."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_post_service, get_user_service
from app.models.post import PostResponse
from app.models.user import FeaturedSourcePage
from app.services.post_service import PostService
from app.services.user_service import UserService

router = APIRouter(prefix="/search", tags=["search"])


@router.get(
    "/people",
    response_model=FeaturedSourcePage,
    status_code=status.HTTP_200_OK,
)
async def search_people(
    q: Annotated[
        str,
        Query(min_length=1, max_length=200, description="Text to search for."),
    ],
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    _: dict = Depends(get_current_user_document),
    user_service: UserService = Depends(get_user_service),
) -> FeaturedSourcePage:
    """Search active users by handle or display name."""
    return await user_service.search_people(query=q, limit=limit, cursor=cursor)


@router.get(
    "/news",
    response_model=PostResponse,
    status_code=status.HTTP_200_OK,
)
async def search_news(
    q: Annotated[
        str,
        Query(min_length=1, max_length=200, description="Text to search for."),
    ],
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict = Depends(get_current_user_document),
    post_service: PostService = Depends(get_post_service),
) -> PostResponse:
    """Search published global news by text."""
    return await post_service.search_news(
        query=q,
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )
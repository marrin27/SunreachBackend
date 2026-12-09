"""Search endpoints for people, news and forums."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import (
    get_forum_service,
    get_post_service,
    get_user_service,
)
from app.models.post import ForumListResponse, PostResponse
from app.models.user import FeaturedSourcePage
from app.services.forum_service import ForumService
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
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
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
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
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


@router.get(
    "/forums",
    response_model=ForumListResponse,
    status_code=status.HTTP_200_OK,
)
async def search_forums(
    q: Annotated[
        str,
        Query(min_length=1, max_length=200, description="Text to search for."),
    ],
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 20,
    current_user: dict = Depends(get_current_user_document),
    forum_service: ForumService = Depends(get_forum_service),
) -> ForumListResponse:
    """Search every forum by title, route slug or description."""
    return await forum_service.search_forums(
        current_user=current_user,
        query=q,
        limit=limit,
    )

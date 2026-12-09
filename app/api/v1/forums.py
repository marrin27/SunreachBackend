"""Forum post endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import (
    get_current_user_document,
    get_optional_current_user_document,
)
from app.dependencies.services import (
    get_forum_service,
    get_post_repository,
    get_post_service,
    get_subscriptions_repository,
)
from app.mappers.forum_mapper import build_forum_response
from app.models.post import (
    ForumListResponse,
    ForumResponse,
    PostEntityType,
    PostResponse,
)
from app.repositories.post_repository import PostRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.services.forum_service import ForumService
from app.services.post_service import PostService

router = APIRouter(prefix="/forums", tags=["forums"])


@router.get(
    "",
    response_model=ForumListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_joined_forums(
    current_user: dict = Depends(get_current_user_document),
    subscriptions_repository: SubscriptionsRepository = Depends(get_subscriptions_repository),
    post_repository: PostRepository = Depends(get_post_repository),
) -> ForumListResponse:
    """Return forums joined by the authenticated user."""
    forum_ids = await subscriptions_repository.find_joined_forum_ids(
        str(current_user["_id"])
    )
    forums_by_id = await post_repository.find_forums_by_ids(set(forum_ids))
    forums = [
        build_forum_response(forums_by_id[forum_id], is_member=True)
        for forum_id in forum_ids
        if forum_id in forums_by_id
    ]

    return ForumListResponse(
        items=forums,
        count=len(forums),
    )


@router.get(
    "/discover",
    response_model=ForumListResponse,
    status_code=status.HTTP_200_OK,
)
async def discover_forums(
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 10,
    current_user: dict = Depends(get_current_user_document),
    forum_service: ForumService = Depends(get_forum_service),
) -> ForumListResponse:
    """Return recommended forums the authenticated user has not joined."""
    return await forum_service.discover_forums(
        current_user=current_user,
        limit=limit,
    )


@router.get(
    "/{forumId}",
    response_model=ForumResponse,
    status_code=status.HTTP_200_OK,
)
async def get_forum(
    forumId: str,
    current_user: dict = Depends(get_current_user_document),
    forum_service: ForumService = Depends(get_forum_service),
) -> ForumResponse:
    """Return one forum, public to every authenticated user.

    Accepts either a backend forum id (Mongo ObjectId) or a route slug.
    """
    return await forum_service.get_forum(
        identifier=forumId,
        current_user=current_user,
    )


@router.get(
    "/{forumId}/posts",
    response_model=PostResponse,
    status_code=status.HTTP_200_OK,
)
async def list_forum_posts(
    forumId: str,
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
    """Return visible posts published in a forum container.

    Accepts either a backend forum id (Mongo ObjectId) or a route slug.
    """
    return await post_service.list_forum_posts(
        forum_id=forumId,
        current_user=current_user,
        types=types,
        limit=limit,
        cursor=cursor,
    )
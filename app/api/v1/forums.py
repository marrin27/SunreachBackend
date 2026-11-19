"""Forum post endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import (
    get_current_user_document,
    get_optional_current_user_document,
)
from app.dependencies.services import (
    get_post_repository,
    get_post_service,
    get_subscriptions_repository,
)
from app.models.post import (
    ForumListResponse,
    PostEntityType,
    PostForumSummary,
    PostResponse,
)
from app.repositories.post_repository import PostRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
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
        PostForumSummary.model_validate(
            {
                "_id": str(forums_by_id[forum_id].get("_id")),
                "title": str(forums_by_id[forum_id].get("title") or "Forum"),
                "routeSlug": str(
                    forums_by_id[forum_id].get("routeSlug")
                    or forums_by_id[forum_id].get("_id")
                ),
                "bannerUrl": forums_by_id[forum_id].get("bannerUrl"),
                "bannerAlt": forums_by_id[forum_id].get("bannerAlt"),
            }
        )
        for forum_id in forum_ids
        if forum_id in forums_by_id
    ]

    return ForumListResponse(
        items=forums,
        count=len(forums),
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
        Query(ge=1, le=50, description="Maximum number of elements."),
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
"""Forum feed endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import (
    get_current_user_document,
    get_optional_current_user_document,
)
from app.dependencies.services import (
    get_feed_repository,
    get_feed_service,
    get_subscriptions_repository,
)
from app.models.feed import (
    FeedEntityType,
    FeedForumSummary,
    FeedResponse,
    ForumListResponse,
)
from app.repositories.feed_repository import FeedRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.services.feed_service import FeedService


router = APIRouter(prefix="/forums", tags=["forums"])


@router.get(
    "",
    response_model=ForumListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_joined_forums(
    current_user: dict = Depends(get_current_user_document),
    subscriptions_repository: SubscriptionsRepository = Depends(
        get_subscriptions_repository
    ),
    feed_repository: FeedRepository = Depends(get_feed_repository),
) -> ForumListResponse:
    """Return forums joined by the authenticated user."""
    forum_ids = await subscriptions_repository.find_joined_forum_ids(
        str(current_user["_id"])
    )
    forums_by_id = await feed_repository.find_forums_by_ids(set(forum_ids))
    forums = [
        FeedForumSummary.model_validate(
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
    "/{route_slug}/feeds",
    response_model=FeedResponse,
    status_code=status.HTTP_200_OK,
)
async def list_forum_feeds(
    route_slug: str,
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
    """Return visible feeds published in a forum container."""
    return await feed_service.list_forum_feeds(
        route_slug=route_slug,
        current_user=current_user,
        types=types,
        limit=limit,
        cursor=cursor,
    )

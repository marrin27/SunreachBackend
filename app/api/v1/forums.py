"""Forum feed endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_optional_current_user_document
from app.dependencies.services import get_feed_service
from app.models.feed import FeedEntityType, FeedResponse
from app.services.feed_service import FeedService


router = APIRouter(prefix="/forums", tags=["forums"])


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

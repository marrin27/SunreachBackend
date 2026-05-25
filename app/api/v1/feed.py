"""Feed read and interaction endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_feed_interaction_service, get_feed_service
from app.models.feed import FeedEntityType, FeedSource, FeedResponse
from app.models.feed_interaction import FeedInteractionResponse, VoteRequest
from app.services.feed_interaction_service import FeedInteractionService
from app.services.feed_service import FeedService


router = APIRouter(prefix="/feeds", tags=["feed"])


@router.get(
    "",
    response_model=FeedResponse,
    status_code=status.HTTP_200_OK,
)
async def get_feed(
    source: Annotated[
        FeedSource,
        Query(description="Feed source: users or forums."),
    ] = "users",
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
    current_user: dict = Depends(get_current_user_document),
    feed_service: FeedService = Depends(get_feed_service),
) -> FeedResponse:
    """Return the authenticated user's personalized feed page."""
    return await feed_service.get_feed(
        current_user=current_user,
        source=source,
        types=types,
        limit=limit,
        cursor=cursor,
    )


@router.post(
    "/{entity_type}/{post_id}/vote",
    response_model=FeedInteractionResponse,
    status_code=status.HTTP_200_OK,
)
async def vote_feed_item(
    entity_type: FeedEntityType,
    post_id: str,
    payload: VoteRequest,
    current_user: dict = Depends(get_current_user_document),
    feed_interaction_service: FeedInteractionService = Depends(
        get_feed_interaction_service
    ),
) -> FeedInteractionResponse:
    """Register or update the authenticated user's vote for a feed item."""
    return await feed_interaction_service.vote(
        current_user=current_user,
        entity_type=entity_type,
        post_id=post_id,
        value=payload.value,
    )


@router.post(
    "/{entity_type}/{post_id}/repost",
    response_model=FeedInteractionResponse,
    status_code=status.HTTP_200_OK,
)
async def repost_feed_item(
    entity_type: FeedEntityType,
    post_id: str,
    current_user: dict = Depends(get_current_user_document),
    feed_interaction_service: FeedInteractionService = Depends(
        get_feed_interaction_service
    ),
) -> FeedInteractionResponse:
    """Register the authenticated user's repost for a feed item."""
    return await feed_interaction_service.repost(
        current_user=current_user,
        entity_type=entity_type,
        post_id=post_id,
    )

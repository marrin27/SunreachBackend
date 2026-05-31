"""Feed read and interaction endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from app.dependencies.auth import get_current_user_document, get_optional_current_user_document
from app.dependencies.services import get_feed_interaction_service, get_feed_service
from app.models.feed import (
    FeedCreateRequest,
    FeedCommentsPageResponse,
    FeedDetailResponse,
    FeedEntityType,
    FeedResponse,
    FeedRouteScope,
    FeedSource,
)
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
    ] = "global",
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
    "",
    response_model=FeedDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_feed(
    payload: FeedCreateRequest,
    current_user: dict = Depends(get_current_user_document),
    feed_service: FeedService = Depends(get_feed_service),
) -> FeedDetailResponse:
    """Create a unified feed document."""
    return await feed_service.create_feed(
        current_user=current_user,
        payload=payload,
    )


@router.get(
    "/{scope}/{owner_slug}/{feed_type}/{public_id}",
    response_model=FeedDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_feed_detail(
    scope: FeedRouteScope,
    owner_slug: str,
    feed_type: FeedEntityType,
    public_id: str,
    current_user: dict | None = Depends(get_optional_current_user_document),
    feed_service: FeedService = Depends(get_feed_service),
) -> FeedDetailResponse:
    """Resolve and return a public feed route."""
    return await feed_service.get_public_detail(
        scope=scope,
        owner_slug=owner_slug,
        feed_type=feed_type,
        public_id=public_id,
        current_user=current_user,
    )


@router.get(
    "/{scope}/{owner_slug}/{feed_type}/{public_id}/comments",
    response_model=FeedCommentsPageResponse,
    status_code=status.HTTP_200_OK,
)
async def list_feed_parent_comments(
    scope: FeedRouteScope,
    owner_slug: str,
    feed_type: FeedEntityType,
    public_id: str,
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of comments."),
    ] = 10,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict | None = Depends(get_optional_current_user_document),
    feed_service: FeedService = Depends(get_feed_service),
) -> FeedCommentsPageResponse:
    """Return a page of parent comments for a public feed route."""
    return await feed_service.list_parent_comments(
        scope=scope,
        owner_slug=owner_slug,
        feed_type=feed_type,
        public_id=public_id,
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )


@router.get(
    "/{scope}/{owner_slug}/{feed_type}/{public_id}/comments/{comment_id}/replies",
    response_model=FeedCommentsPageResponse,
    status_code=status.HTTP_200_OK,
)
async def list_feed_comment_replies(
    scope: FeedRouteScope,
    owner_slug: str,
    feed_type: FeedEntityType,
    public_id: str,
    comment_id: str,
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of replies."),
    ] = 10,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict | None = Depends(get_optional_current_user_document),
    feed_service: FeedService = Depends(get_feed_service),
) -> FeedCommentsPageResponse:
    """Return a page of replies for one feed parent comment."""
    return await feed_service.list_comment_replies(
        scope=scope,
        owner_slug=owner_slug,
        feed_type=feed_type,
        public_id=public_id,
        comment_id=comment_id,
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )


@router.post(
    "/{scope}/{owner_slug}/{feed_type}/{public_id}/vote",
    response_model=FeedInteractionResponse,
    status_code=status.HTTP_200_OK,
)
async def vote_feed_item(
    scope: FeedRouteScope,
    owner_slug: str,
    feed_type: FeedEntityType,
    public_id: str,
    payload: VoteRequest,
    current_user: dict = Depends(get_current_user_document),
    feed_interaction_service: FeedInteractionService = Depends(
        get_feed_interaction_service
    ),
) -> FeedInteractionResponse:
    """Register or update the authenticated user's vote for a feed item."""
    return await feed_interaction_service.vote(
        current_user=current_user,
        scope=scope,
        owner_slug=owner_slug,
        feed_type=feed_type,
        public_id=public_id,
        value=payload.value,
    )


@router.delete(
    "/{scope}/{owner_slug}/{feed_type}/{public_id}/vote",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_feed_item_vote(
    scope: FeedRouteScope,
    owner_slug: str,
    feed_type: FeedEntityType,
    public_id: str,
    current_user: dict = Depends(get_current_user_document),
    feed_interaction_service: FeedInteractionService = Depends(
        get_feed_interaction_service
    ),
) -> Response:
    """Remove the authenticated user's vote from a feed item."""
    await feed_interaction_service.delete_vote(
        current_user=current_user,
        scope=scope,
        owner_slug=owner_slug,
        feed_type=feed_type,
        public_id=public_id,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{scope}/{owner_slug}/{feed_type}/{public_id}/repost",
    response_model=FeedInteractionResponse,
    status_code=status.HTTP_200_OK,
)
async def repost_feed_item(
    scope: FeedRouteScope,
    owner_slug: str,
    feed_type: FeedEntityType,
    public_id: str,
    current_user: dict = Depends(get_current_user_document),
    feed_interaction_service: FeedInteractionService = Depends(
        get_feed_interaction_service
    ),
) -> FeedInteractionResponse:
    """Register the authenticated user's repost for a feed item."""
    return await feed_interaction_service.repost(
        current_user=current_user,
        scope=scope,
        owner_slug=owner_slug,
        feed_type=feed_type,
        public_id=public_id,
    )

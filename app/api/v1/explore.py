"""Explore endpoints: trends read-only (v0)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_explore_service
from app.models.explore import TrendListResponse
from app.models.post import PostResponse
from app.services.explore_service import ExploreService

router = APIRouter(prefix="/explore", tags=["explore"])


@router.get(
    "/timelines",
    response_model=TrendListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_timelines(
    tabId: Annotated[
        str | None,
        Query(max_length=64, description="Only return the trends of this tab."),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 50,
    _: dict = Depends(get_current_user_document),
    explore_service: ExploreService = Depends(get_explore_service),
) -> TrendListResponse:
    """Return trends ordered by tab and position."""
    return await explore_service.list_timelines(tab_id=tabId, limit=limit)


@router.get(
    "/top-trends",
    response_model=TrendListResponse,
    status_code=status.HTTP_200_OK,
)
async def list_top_trends(
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 3,
    _: dict = Depends(get_current_user_document),
    explore_service: ExploreService = Depends(get_explore_service),
) -> TrendListResponse:
    """Return the most mentioned trends of the for-you tab."""
    return await explore_service.list_top_trends(limit=limit)


@router.get(
    "/trends/{trendId}/posts",
    response_model=PostResponse,
    status_code=status.HTTP_200_OK,
)
async def list_trend_posts(
    trendId: str,
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict = Depends(get_current_user_document),
    explore_service: ExploreService = Depends(get_explore_service),
) -> PostResponse:
    """Return the news shown under a trend.

    Temporary selection until trends are AI-generated: posts listed in the
    trend's optional `postIds`, then posts mentioning its topic, then recent
    public news, so the detail is never empty.
    """
    return await explore_service.list_trend_posts(
        trend_id=trendId,
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )

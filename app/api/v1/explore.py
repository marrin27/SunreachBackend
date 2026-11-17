"""Explore endpoints: trends read-only (v0)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_explore_service
from app.models.explore import TrendListResponse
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
        Query(ge=1, le=50, description="Maximum number of elements."),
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
        Query(ge=1, le=50, description="Maximum number of elements."),
    ] = 3,
    _: dict = Depends(get_current_user_document),
    explore_service: ExploreService = Depends(get_explore_service),
) -> TrendListResponse:
    """Return the most mentioned trends of the for-you tab."""
    return await explore_service.list_top_trends(limit=limit)

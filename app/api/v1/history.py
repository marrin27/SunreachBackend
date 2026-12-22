"""View-history endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_history_service
from app.models.history import (
    HistoryCreateRequest,
    HistoryCreateResponse,
    HistoryResponse,
)
from app.services.history_service import HistoryService

router = APIRouter(prefix="/history", tags=["history"])


@router.post(
    "",
    response_model=HistoryCreateResponse,
    status_code=status.HTTP_200_OK,
)
async def record_view(
    payload: HistoryCreateRequest,
    current_user: dict = Depends(get_current_user_document),
    history_service: HistoryService = Depends(get_history_service),
) -> HistoryCreateResponse:
    """Record that the authenticated user viewed a post."""
    return await history_service.record_view(
        current_user=current_user,
        post_id=payload.postId,
    )


@router.get(
    "",
    response_model=HistoryResponse,
    status_code=status.HTTP_200_OK,
)
async def list_history(
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict = Depends(get_current_user_document),
    history_service: HistoryService = Depends(get_history_service),
) -> HistoryResponse:
    """Return the viewing history of the authenticated user, newest first."""
    return await history_service.list_history(
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )


@router.delete("/{postId}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_history_entry(
    postId: str,
    current_user: dict = Depends(get_current_user_document),
    history_service: HistoryService = Depends(get_history_service),
):
    """Delete one history entry (idempotent)."""
    await history_service.delete_entry(current_user=current_user, post_id=postId)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_history(
    current_user: dict = Depends(get_current_user_document),
    history_service: HistoryService = Depends(get_history_service),
):
    """Delete the whole history of the authenticated user."""
    await history_service.delete_all(current_user=current_user)

"""Notification endpoints (v0: read-only)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_notification_service
from app.models.notification import NotificationResponse
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get(
    "",
    response_model=NotificationResponse,
    status_code=status.HTTP_200_OK,
)
async def list_notifications(
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of elements."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Pagination cursor returned by the previous response."),
    ] = None,
    current_user: dict = Depends(get_current_user_document),
    notification_service: NotificationService = Depends(get_notification_service),
) -> NotificationResponse:
    """Return the notifications of the authenticated user, newest first."""
    return await notification_service.list_notifications(
        current_user=current_user,
        limit=limit,
        cursor=cursor,
    )

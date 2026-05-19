from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_feed_service
from app.models.feed import FeedEntityType, FeedSource, FeedResponse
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
        Query(description="Origen del feed: users o forums."),
    ] = "users",
    types: Annotated[
        list[FeedEntityType] | None,
        Query(description="Tipos a devolver. Repetible: types=news&types=opinion."),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Número máximo de elementos."),
    ] = 20,
    cursor: Annotated[
        str | None,
        Query(description="Cursor de paginación devuelto por la respuesta anterior."),
    ] = None,
    current_user: dict = Depends(get_current_user_document),
    feed_service: FeedService = Depends(get_feed_service),
) -> FeedResponse:
    return await feed_service.get_feed(
        current_user=current_user,
        source=source,
        types=types,
        limit=limit,
        cursor=cursor,
    )
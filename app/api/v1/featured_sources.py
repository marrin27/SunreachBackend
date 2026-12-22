from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.dependencies.services import get_user_service
from app.models.user import FeaturedSource
from app.services.user_service import UserService

router = APIRouter(
    prefix="/featured-sources",
    tags=["featured-sources"],
)


@router.get(
    "",
    response_model=list[FeaturedSource],
    status_code=status.HTTP_200_OK,
)
async def get_featured_sources(
    user_service: UserService = Depends(get_user_service),
) -> list[FeaturedSource]:
    """Return up to three active registered users with public profiles."""
    return await user_service.list_featured_sources()

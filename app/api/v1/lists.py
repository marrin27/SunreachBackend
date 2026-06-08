from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_list_service
from app.models.list import (
    ListCreateRequest,
    ListFeedCreateRequest,
    ListFeedItemResponse,
    ListFeedPositionUpdateRequest,
    ListPageResponse,
    ListResponse,
    ListFeedsPageResponse,
)
from app.services.list_service import ListService


router = APIRouter(prefix="/lists", tags=["lists"])


@router.post(
    "",
    response_model=ListResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_list(
    payload: ListCreateRequest,
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> dict[str, Any]:
    """Create a new custom list."""
    return await list_service.create_list(
        current_user=current_user,
        payload=payload,
    )


@router.get(
    "",
    response_model=ListPageResponse,
    status_code=status.HTTP_200_OK,
)
async def get_my_lists(
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListPageResponse:
    """Return the authenticated user's own lists plus public lists they follow."""
    return await list_service.list_my_and_followed_lists(current_user=current_user)


@router.post(
    "/{id}",
    status_code=status.HTTP_201_CREATED,
)
async def save_public_list(
    id: str = Path(..., description="Identifier of the public list to follow."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> Response:
    """Save or follow a public list created by another user."""
    created = await list_service.save_public_list(
        current_user=current_user,
        list_id=id,
    )

    if created:
        return Response(status_code=status.HTTP_201_CREATED)

    return Response(status_code=status.HTTP_200_OK)


@router.get(
    "/{id}/feeds",
    response_model=ListFeedsPageResponse,
    status_code=status.HTTP_200_OK,
)
async def get_list_feeds(
    id: str = Path(..., description="Identifier of the list."),
    sort: Annotated[
        str | None,
        Query(
            description="Sort criteria: recent, oldest, addedRecent, addedFirst, popular, manual.",
        ),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=50, description="Maximum number of feed relationships to return."),
    ] = 20,
    skip: Annotated[
        int,
        Query(ge=0, description="Number of feed relationships to skip."),
    ] = 0,
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListFeedsPageResponse:
    """Return the feeds attached to a list, applying dynamic sorting and pagination."""
    return await list_service.list_list_feeds(
        current_user=current_user,
        list_id=id,
        sort=sort,
        limit=limit,
        skip=skip,
    )

@router.post(
    "/{id}/feeds/{feedId}",
    response_model=ListFeedItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_feed_to_list(
    id: str = Path(..., description="Identifier of the list to which the feed will be added."),
    feedId: str = Path(..., description="Identifier of the feed to add to the list."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListFeedItemResponse:
    """Add a feed to a list and keep preview data synchronized."""
    return await list_service.add_feed_to_list( # need to adjust to use path parameters instead of request body
        current_user=current_user,
        list_id=id,
        feed_id=feedId,
    )


@router.patch(
    "/{id}/feeds/{feedId}/position",
    response_model=ListFeedItemResponse,
    status_code=status.HTTP_200_OK,
)
async def update_list_feed_position(
    id: str = Path(..., description="Identifier of the list to which the feed will be added."),
    feedId: str = Path(..., description="Identifier of the feed whose position will be updated."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListFeedItemResponse:
    """Update the position for a single list-feed relation."""
    return await list_service.update_list_feed_position( # need to adjust to use path parameters instead of request body
        current_user=current_user,
        list_id=id,
        feed_id=feedId,
    )


@router.delete(
    "/{id}/feeds/{feedId}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_list_feed(
    id: str = Path(..., description="Identifier of the list from which the feed will be removed."),
    feedId: str = Path(..., description="Identifier of the feed to remove from the list."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> Response:
    """Remove a feed from a list and refresh the list preview."""
    await list_service.delete_list_feed(
        current_user=current_user,
        list_id=id,
        feed_id=feedId,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)


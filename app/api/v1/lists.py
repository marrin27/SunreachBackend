from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.core.tuning import MAX_PAGE_LIMIT
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_list_service
from app.models.list import (
    ListCreateRequest,
    ListPageResponse,
    ListPostItemResponse,
    ListPostPositionUpdateRequest,
    ListPostsPageResponse,
    ListResponse,
    ListUpdateRequest,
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
    """Return the authenticated user's own lists plus public lists they saved."""
    return await list_service.list_my_and_saved_lists(current_user=current_user)


@router.get(
    "/{listId}",
    response_model=ListResponse,
    status_code=status.HTTP_200_OK,
)
async def get_list(
    listId: str = Path(..., description="Identifier of the list."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListResponse:
    """Return the metadata of one list readable by the authenticated user."""
    return await list_service.get_list(current_user=current_user, list_id=listId)


@router.post(
    "/{listId}",
    status_code=status.HTTP_201_CREATED,
)
async def save_public_list(
    listId: str = Path(..., description="Identifier of the public list to save."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> Response:
    """Save a public list created by another user."""
    created = await list_service.save_public_list(
        current_user=current_user,
        list_id=listId,
    )

    if created:
        return Response(status_code=status.HTTP_201_CREATED)

    return Response(status_code=status.HTTP_200_OK)


@router.delete(
    "/{listId}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_list(
    listId: str = Path(..., description="Identifier of the list to remove."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> Response:
    """Delete an owned list or remove another user's list from saved lists."""
    await list_service.remove_list(
        current_user=current_user,
        list_id=listId,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/{listId}/posts",
    response_model=ListPostsPageResponse,
    status_code=status.HTTP_200_OK,
)
async def get_list_posts(
    listId: str = Path(..., description="Identifier of the list."),
    sort: Annotated[
        str | None,
        Query(
            description="Sort criteria: recent, oldest, addedRecent, addedFirst, popular, manual.",
        ),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=MAX_PAGE_LIMIT, description="Maximum number of post relationships to return."),
    ] = 20,
    skip: Annotated[
        int,
        Query(ge=0, description="Number of post relationships to skip."),
    ] = 0,
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListPostsPageResponse:
    """Return the posts attached to a list, applying dynamic sorting and pagination."""
    return await list_service.list_list_posts(
        current_user=current_user,
        list_id=listId,
        sort=sort,
        limit=limit,
        skip=skip,
    )


@router.patch(
    "/{listId}",
    response_model=ListResponse,
    status_code=status.HTTP_200_OK,
)
async def update_list(
    payload: ListUpdateRequest,
    listId: str = Path(..., description="Identifier of the list."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> dict[str, Any]:
    """Update the stored settings of a list the requester created."""
    return await list_service.update_list(
        current_user=current_user,
        list_id=listId,
        payload=payload,
    )


@router.post(
    "/{listId}/posts/{postId}",
    response_model=ListPostItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_post_to_list(
    listId: str = Path(..., description="Identifier of the list to which the post will be added."),
    postId: str = Path(..., description="Identifier of the post to add to the list."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListPostItemResponse:
    """Add a post to a list and keep preview data synchronized."""
    return await list_service.add_post_to_list(
        current_user=current_user,
        list_id=listId,
        post_id=postId,
    )


@router.patch(
    "/{listId}/posts/{postId}/position",
    response_model=ListPostItemResponse,
    status_code=status.HTTP_200_OK,
)
async def update_list_post_position(
    payload: ListPostPositionUpdateRequest,
    listId: str = Path(..., description="Identifier of the list."),
    postId: str = Path(..., description="Identifier of the post whose position will be updated."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> ListPostItemResponse:
    """Update the position for a single list-post relation."""
    return await list_service.update_list_post_position(
        current_user=current_user,
        list_id=listId,
        post_id=postId,
        payload=payload,
    )


@router.delete(
    "/{listId}/posts/{postId}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_list_post(
    listId: str = Path(..., description="Identifier of the list from which the post will be removed."),
    postId: str = Path(..., description="Identifier of the post to remove from the list."),
    current_user: dict = Depends(get_current_user_document),
    list_service: ListService = Depends(get_list_service),
) -> Response:
    """Remove a post from a list and refresh the list preview."""
    await list_service.delete_list_post(
        current_user=current_user,
        list_id=listId,
        post_id=postId,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)
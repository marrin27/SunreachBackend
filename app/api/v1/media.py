"""Media upload, lookup, and deletion endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Response, UploadFile, status

from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_media_service
from app.models.media import MediaResponse
from app.services.media_service import MediaService


router = APIRouter(prefix="/media", tags=["media"])


@router.post(
    "",
    response_model=MediaResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_media(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user_document),
    media_service: MediaService = Depends(get_media_service),
) -> MediaResponse:
    """Upload one media file and return its metadata plus public URL."""
    return await media_service.upload_file(
        file=file,
        current_user=current_user,
    )


@router.get(
    "/{media_id}",
    response_model=MediaResponse,
    status_code=status.HTTP_200_OK,
)
async def get_media(
    media_id: str,
    _: dict = Depends(get_current_user_document),
    media_service: MediaService = Depends(get_media_service),
) -> MediaResponse:
    """Return media metadata and a frontend-usable URL."""
    return await media_service.get_media(media_id)


@router.delete(
    "/{media_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_media(
    media_id: str,
    current_user: dict = Depends(get_current_user_document),
    media_service: MediaService = Depends(get_media_service),
) -> Response:
    """Delete a media object and its stored metadata."""
    await media_service.delete_media(
        media_id=media_id,
        current_user=current_user,
    )

    return Response(status_code=status.HTTP_204_NO_CONTENT)

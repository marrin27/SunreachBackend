from __future__ import annotations

import hashlib
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings
from app.models.media import MediaResponse
from app.repositories.media_repository import MediaRepository
from app.services.media_storage import MediaStorage

settings = get_settings()


# Maps accepted MIME types to their logical storage directory and fallback suffix.
ALLOWED_MEDIA_TYPES = {
    "image/jpeg": ("images", ".jpg"),
    "image/jpg": ("images", ".jpg"),
    "image/png": ("images", ".png"),
    "image/webp": ("images", ".webp"),
    "image/gif": ("images", ".gif"),
    "video/mp4": ("videos", ".mp4"),
    "video/webm": ("videos", ".webm"),
    "video/quicktime": ("videos", ".mov"),
    "audio/mpeg": ("audios", ".mp3"),
    "audio/mp3": ("audios", ".mp3"),
    "audio/wav": ("audios", ".wav"),
    "audio/ogg": ("audios", ".ogg"),
}


class MediaService:
    """Coordinate media validation, storage, and metadata persistence."""

    def __init__(
        self,
        *,
        media_repository: MediaRepository,
        media_storage: MediaStorage,
    ) -> None:
        self.media_repository = media_repository
        self.media_storage = media_storage

    async def upload_file(
        self,
        *,
        file: UploadFile,
        current_user: dict[str, Any],
    ) -> MediaResponse:
        """Validate and store an uploaded media file."""
        content_type = self._validate_content_type(file.content_type)
        original_filename = self._get_original_filename(file)
        media_id = uuid4().hex
        created_at = datetime.now(UTC)
        object_key = self._build_object_key(
            media_id=media_id,
            original_filename=original_filename,
            content_type=content_type,
            created_at=created_at,
        )
        temporary_path: str | None = None

        # File storage and metadata persistence are separate systems, so a
        # later failure triggers best-effort cleanup of the copied object.
        try:
            temporary_path, size_bytes, sha256 = await self._persist_upload_temporarily(
                file
            )

            await self.media_storage.save_file(
                temporary_path,
                object_key,
                content_type,
            )

            document = {
                "id": media_id,
                "object_key": object_key,
                "original_filename": original_filename,
                "content_type": content_type,
                "size_bytes": size_bytes,
                "sha256": sha256,
                "status": "ready",
                "created_at": created_at,
                "created_by": str(current_user["_id"]),
            }

            await self.media_repository.create(document)

            return await self._build_response(document)
        except Exception:
            try:
                await self.media_storage.delete_file(object_key)
            except Exception:
                # The original upload error is more useful than cleanup failures.
                pass
            raise
        finally:
            if temporary_path is not None and os.path.exists(temporary_path):
                os.remove(temporary_path)

    async def get_media(self, media_id: str) -> MediaResponse:
        """Return ready media metadata plus a URL resolved by the storage adapter."""
        document = await self._get_ready_media_document(media_id)

        return await self._build_response(document)

    async def delete_media(
        self,
        *,
        media_id: str,
        current_user: dict[str, Any],
    ) -> None:
        """Delete a media file owned by the authenticated user."""
        document = await self._get_ready_media_document(media_id)

        if document.get("created_by") != str(current_user["_id"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot delete this media file.",
            )

        await self.media_storage.delete_file(str(document["object_key"]))
        await self.media_repository.mark_deleted(media_id)

    def _validate_content_type(self, content_type: str | None) -> str:
        """Reject uploads outside the supported media MIME types."""
        if content_type not in ALLOWED_MEDIA_TYPES:
            raise HTTPException(
                status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                detail="Unsupported media type.",
            )

        return content_type

    @staticmethod
    def _get_original_filename(file: UploadFile) -> str:
        """Return a safe basename for the uploaded filename."""
        filename = Path(file.filename or "media").name.strip()

        return filename or "media"

    def _build_object_key(
        self,
        *,
        media_id: str,
        original_filename: str,
        content_type: str,
        created_at: datetime,
    ) -> str:
        """Build the storage key without leaking local filesystem paths."""
        media_dir, default_extension = ALLOWED_MEDIA_TYPES[content_type]
        extension = Path(original_filename).suffix.lower() or default_extension

        return (
            f"{media_dir}/"
            f"{created_at:%Y}/"
            f"{created_at:%m}/"
            f"{media_id}{extension}"
        )

    async def _persist_upload_temporarily(
        self,
        file: UploadFile,
    ) -> tuple[str, int, str]:
        """Stream the upload to a temporary file while hashing and enforcing size."""
        fd, temporary_path = tempfile.mkstemp(prefix="media-upload-", suffix=".tmp")
        size_bytes = 0
        sha256 = hashlib.sha256()

        try:
            with os.fdopen(fd, "wb") as temporary_file:
                while True:
                    chunk = await file.read(1024 * 1024)

                    if not chunk:
                        break

                    size_bytes += len(chunk)

                    if size_bytes > settings.max_media_size_bytes:
                        raise HTTPException(
                            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                            detail="Media file is too large.",
                        )

                    sha256.update(chunk)
                    temporary_file.write(chunk)
        except Exception:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)
            raise
        finally:
            await file.close()

        return temporary_path, size_bytes, sha256.hexdigest()

    async def _get_ready_media_document(self, media_id: str) -> dict[str, Any]:
        """Load media metadata that is still available to clients."""
        document = await self.media_repository.find_by_id(media_id)

        if document is None or document.get("status") != "ready":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Media not found.",
            )

        return document

    async def _build_response(self, document: dict[str, Any]) -> MediaResponse:
        """Convert stored metadata into the public API response."""
        return MediaResponse(
            id=str(document["id"]),
            original_filename=str(document["original_filename"]),
            content_type=str(document["content_type"]),
            size_bytes=int(document["size_bytes"]),
            sha256=str(document["sha256"]),
            url=await self.media_storage.get_url(str(document["object_key"])),
            status=document.get("status", "ready"),
            created_at=document["created_at"],
        )

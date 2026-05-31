"""Persistence operations for media metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class MediaRepository:
    """Store media metadata separately from binary object storage."""

    def __init__(self, media_collection: Any) -> None:
        self.media_collection = media_collection

    async def create(self, document: dict[str, Any]) -> dict[str, Any]:
        """Persist a new media metadata document."""
        await self.media_collection.insert_one(document)

        return document

    async def find_by_id(self, media_id: str) -> dict[str, Any] | None:
        """Find media metadata by its public media identifier."""
        return await self.media_collection.find_one({"id": media_id})

    async def mark_deleted(self, media_id: str) -> None:
        """Soft-delete media metadata after its object has been removed."""
        await self.media_collection.update_one(
            {
                "id": media_id,
            },
            {
                "$set": {
                    "status": "deleted",
                    "deleted_at": datetime.now(timezone.utc),
                }
            },
        )

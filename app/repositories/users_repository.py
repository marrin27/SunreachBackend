from __future__ import annotations

"""Repository layer for user lookup against MongoDB."""

from typing import Any

from bson import ObjectId

from app.utils.normalization import normalize_email, normalize_handle


class UsersRepository:
    def __init__(self, users_collection: Any) -> None:
        self.users_collection = users_collection

    async def find_by_identifier(self, identifier: str) -> dict[str, Any] | None:
        """Find a user document by normalized email or handle."""
        email_normalized = normalize_email(identifier)
        handle_normalized = normalize_handle(identifier)

        return await self.users_collection.find_one(
            {
                "$or": [
                    {"emailNormalized": email_normalized},
                    {"handleNormalized": handle_normalized},
                ]
            }
        )

    async def find_by_id(self, user_id: str) -> dict[str, Any] | None:
        """Find a user document by its string or ObjectId identifier."""
        filters: list[dict[str, Any]] = [{"_id": user_id}]

        if ObjectId.is_valid(user_id):
            filters.append({"_id": ObjectId(user_id)})

        return await self.users_collection.find_one({"$or": filters})
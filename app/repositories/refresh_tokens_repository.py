"""Persistence operations for refresh-token rotation and revocation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


class RefreshTokensRepository:
    """Store and revoke refresh-token records."""

    def __init__(self, refresh_tokens_collection: Any) -> None:
        self.refresh_tokens_collection = refresh_tokens_collection

    async def create(
        self,
        *,
        user_id: str,
        jti: str,
        family_id: str,
        token_hash: str,
        expires_at: datetime,
        remember: bool = True,
    ) -> dict[str, Any]:
        """Create a refresh-token record for a token family."""
        now = datetime.now(UTC)

        document = {
            "userId": user_id,
            "jti": jti,
            "familyId": family_id,
            "tokenHash": token_hash,
            "remember": remember,
            "createdAt": now,
            "expiresAt": expires_at,
            "revokedAt": None,
            "replacedByJti": None,
            "reason": None,
        }

        result = await self.refresh_tokens_collection.insert_one(document)

        created_document = await self.refresh_tokens_collection.find_one(
            {"_id": result.inserted_id}
        )

        return created_document

    async def find_by_token_hash(
        self,
        token_hash: str,
    ) -> dict[str, Any] | None:
        """Find an active or historical refresh token by its hash."""
        return await self.refresh_tokens_collection.find_one(
            {"tokenHash": token_hash}
        )

    async def revoke_by_token_hash(
        self,
        *,
        token_hash: str,
        reason: str,
        replaced_by_jti: str | None = None,
    ) -> None:
        """Revoke one refresh token by hash."""
        await self.refresh_tokens_collection.update_one(
            {
                "tokenHash": token_hash,
                "revokedAt": None,
            },
            {
                "$set": {
                    "revokedAt": datetime.now(UTC),
                    "reason": reason,
                    "replacedByJti": replaced_by_jti,
                }
            },
        )

    async def revoke_family(
        self,
        *,
        family_id: str,
        reason: str,
    ) -> None:
        """Revoke every non-revoked token in a token family."""
        await self.refresh_tokens_collection.update_many(
            {
                "familyId": family_id,
                "revokedAt": None,
            },
            {
                "$set": {
                    "revokedAt": datetime.now(UTC),
                    "reason": reason,
                }
            },
        )

    async def revoke_all_for_user(
        self,
        *,
        user_id: str,
        reason: str,
    ) -> None:
        """Revoke every non-revoked refresh token for a user."""
        await self.refresh_tokens_collection.update_many(
            {
                "userId": user_id,
                "revokedAt": None,
            },
            {
                "$set": {
                    "revokedAt": datetime.now(UTC),
                    "reason": reason,
                }
            },
        )

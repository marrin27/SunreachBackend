from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class RefreshTokensRepository:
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
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)

        document = {
            "userId": user_id,
            "jti": jti,
            "familyId": family_id,
            "tokenHash": token_hash,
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
        await self.refresh_tokens_collection.update_one(
            {
                "tokenHash": token_hash,
                "revokedAt": None,
            },
            {
                "$set": {
                    "revokedAt": datetime.now(timezone.utc),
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
        await self.refresh_tokens_collection.update_many(
            {
                "familyId": family_id,
                "revokedAt": None,
            },
            {
                "$set": {
                    "revokedAt": datetime.now(timezone.utc),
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
        await self.refresh_tokens_collection.update_many(
            {
                "userId": user_id,
                "revokedAt": None,
            },
            {
                "$set": {
                    "revokedAt": datetime.now(timezone.utc),
                    "reason": reason,
                }
            },
        )
from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.models.feed import FeedEntityType
from app.models.feed_interaction import FeedInteractionResponse
from app.repositories.feed_interactions_repository import FeedInteractionsRepository
from app.repositories.feed_repository import FeedRepository


class FeedInteractionService:
    """Business rules for user interactions with feed entities."""

    def __init__(
        self,
        *,
        feed_repository: FeedRepository,
        feed_interactions_repository: FeedInteractionsRepository,
    ) -> None:
        self.feed_repository = feed_repository
        self.feed_interactions_repository = feed_interactions_repository

    async def vote(
        self,
        *,
        current_user: dict[str, Any],
        entity_type: FeedEntityType,
        post_id: str,
        value: int,
    ) -> FeedInteractionResponse:
        """Register a like or dislike and keep entity counters in sync."""
        await self._ensure_post_exists(
            entity_type=entity_type,
            post_id=post_id,
        )
        user_id = str(current_user["_id"])
        interaction, previous_value = await self.feed_interactions_repository.upsert_vote(
            post_id=post_id,
            user_id=user_id,
            entity_type=entity_type,
            value=value,
        )

        if previous_value != value:
            await self.feed_repository.apply_vote_delta(
                entity_type=entity_type,
                post_id=post_id,
                previous_value=previous_value,
                new_value=value,
            )

        return self._build_response(interaction)

    async def repost(
        self,
        *,
        current_user: dict[str, Any],
        entity_type: FeedEntityType,
        post_id: str,
    ) -> FeedInteractionResponse:
        """Register an idempotent repost and update counters when needed."""
        await self._ensure_post_exists(
            entity_type=entity_type,
            post_id=post_id,
        )
        user_id = str(current_user["_id"])
        interaction, became_active = (
            await self.feed_interactions_repository.upsert_repost(
                post_id=post_id,
                user_id=user_id,
                entity_type=entity_type,
            )
        )

        if became_active:
            await self.feed_repository.increment_reposts(
                entity_type=entity_type,
                post_id=post_id,
            )

        return self._build_response(interaction)

    async def _ensure_post_exists(
        self,
        *,
        entity_type: FeedEntityType,
        post_id: str,
    ) -> None:
        """Fail fast before writing interactions for missing feed items."""
        document = await self.feed_repository.find_entity_by_id(
            entity_type=entity_type,
            post_id=post_id,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Feed item not found.",
            )

    @staticmethod
    def _build_response(
        interaction: dict[str, Any],
    ) -> FeedInteractionResponse:
        """Return the persisted interaction state to keep clients synchronized."""
        return FeedInteractionResponse(
            postId=str(interaction["postId"]),
            userId=str(interaction["userId"]),
            entityType=interaction["entityType"],
            kind=interaction["kind"],
            value=int(interaction["value"]),
            createdAt=interaction["createdAt"],
            updatedAt=interaction["updatedAt"],
        )

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.models.feed import FeedEntityType, FeedRouteScope
from app.models.feed_interaction import FeedInteractionResponse
from app.repositories.feed_interactions_repository import FeedInteractionsRepository
from app.repositories.feed_repository import FeedRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.utils.normalization import normalize_handle


class FeedInteractionService:
    """Business rules for user interactions with feed entities."""

    def __init__(
        self,
        *,
        feed_repository: FeedRepository,
        subscriptions_repository: SubscriptionsRepository,
        feed_interactions_repository: FeedInteractionsRepository,
    ) -> None:
        self.feed_repository = feed_repository
        self.subscriptions_repository = subscriptions_repository
        self.feed_interactions_repository = feed_interactions_repository

    async def vote(
        self,
        *,
        current_user: dict[str, Any],
        scope: FeedRouteScope,
        owner_slug: str,
        feed_type: FeedEntityType,
        public_id: str,
        value: int,
    ) -> FeedInteractionResponse:
        """Register a like or dislike and keep entity counters in sync."""
        document = await self._resolve_interactable_feed(
            current_user=current_user,
            scope=scope,
            owner_slug=owner_slug,
            feed_type=feed_type,
            public_id=public_id,
        )
        feed_id = str(document["_id"])
        user_id = str(current_user["_id"])
        interaction, previous_value = await self.feed_interactions_repository.upsert_vote(
            feed_id=feed_id,
            user_id=user_id,
            value=value,
        )

        if previous_value != value:
            await self.feed_repository.apply_vote_delta(
                entity_type=feed_type,
                post_id=feed_id,
                previous_value=previous_value,
                new_value=value,
            )

        return self._build_response(
            interaction=interaction,
            entity_type=feed_type,
            kind="vote",
        )

    async def delete_vote(
        self,
        *,
        current_user: dict[str, Any],
        scope: FeedRouteScope,
        owner_slug: str,
        feed_type: FeedEntityType,
        public_id: str,
    ) -> None:
        """Remove a user's active vote and revert the related public counter."""
        document = await self._resolve_interactable_feed(
            current_user=current_user,
            scope=scope,
            owner_slug=owner_slug,
            feed_type=feed_type,
            public_id=public_id,
        )
        feed_id = str(document["_id"])
        user_id = str(current_user["_id"])
        previous_value = await self.feed_interactions_repository.delete_vote(
            feed_id=feed_id,
            user_id=user_id,
        )

        if previous_value is not None:
            await self.feed_repository.apply_vote_delta(
                entity_type=feed_type,
                post_id=feed_id,
                previous_value=previous_value,
                new_value=None,
            )

    async def repost(
        self,
        *,
        current_user: dict[str, Any],
        scope: FeedRouteScope,
        owner_slug: str,
        feed_type: FeedEntityType,
        public_id: str,
    ) -> FeedInteractionResponse:
        """Register an idempotent repost and update counters when needed."""
        document = await self._resolve_interactable_feed(
            current_user=current_user,
            scope=scope,
            owner_slug=owner_slug,
            feed_type=feed_type,
            public_id=public_id,
        )
        feed_id = str(document["_id"])
        user_id = str(current_user["_id"])
        interaction, became_active = (
            await self.feed_interactions_repository.upsert_repost(
                feed_id=feed_id,
                user_id=user_id,
            )
        )

        if became_active:
            await self.feed_repository.increment_reposts(
                entity_type=feed_type,
                post_id=feed_id,
            )

        return self._build_response(
            interaction=interaction,
            entity_type=feed_type,
            kind="repost",
        )

    async def _resolve_interactable_feed(
        self,
        *,
        current_user: dict[str, Any],
        scope: FeedRouteScope,
        owner_slug: str,
        feed_type: FeedEntityType,
        public_id: str,
    ) -> dict[str, Any]:
        """Resolve a public feed route and ensure the user can interact with it."""
        owner = await self._resolve_owner(scope=scope, owner_slug=owner_slug)
        document = await self.feed_repository.find_by_public_route(
            container_type=self.feed_repository.owner_type_from_scope(scope),
            container_id=str(owner["_id"]),
            feed_type=feed_type,
            public_id=public_id,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Feed item not found.",
            )

        if not await self._can_interact_with_feed(document, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot interact with this feed.",
            )

        return document

    async def _resolve_owner(
        self,
        *,
        scope: FeedRouteScope,
        owner_slug: str,
    ) -> dict[str, Any]:
        if scope == "u":
            owner = await self.feed_repository.find_user_by_handle(
                normalize_handle(owner_slug)
            )
            detail = "User not found."
        else:
            owner = await self.feed_repository.find_forum_by_route_slug(owner_slug)
            detail = "Forum not found."

        if owner is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

        return owner

    async def _can_interact_with_feed(
        self,
        document: dict[str, Any],
        current_user: dict[str, Any],
    ) -> bool:
        visibility_scope = (document.get("visibility") or {}).get("scope")

        if document.get("type") == "news" and visibility_scope == "global":
            return True

        current_user_id = str(current_user["_id"])
        author_id = str(document.get("authorId"))

        if current_user_id == author_id:
            return True

        if visibility_scope == "followers":
            return await self.subscriptions_repository.is_following(
                follower_id=current_user_id,
                following_id=author_id,
            )

        if visibility_scope == "forum":
            container = document.get("container") or {}

            if container.get("type") != "forum":
                return False

            return await self.subscriptions_repository.is_forum_member(
                user_id=current_user_id,
                forum_id=str(container.get("id")),
            )

        return False

    @staticmethod
    def _build_response(
        *,
        interaction: dict[str, Any],
        entity_type: FeedEntityType | None = None,
        kind: str = "vote",
    ) -> FeedInteractionResponse:
        """Return the persisted interaction state to keep clients synchronized."""
        return FeedInteractionResponse(
            feedId=str(interaction["feedId"]),
            userId=str(interaction["userId"]),
            entityType=entity_type or interaction.get("entityType", "news"),
            kind=kind,
            value=int(interaction["value"]),
            createdAt=interaction["createdAt"],
            updatedAt=interaction["updatedAt"],
        )

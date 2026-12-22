from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.models.post import PostEntityType, PostRouteScope
from app.models.post_interaction import PostInteractionResponse
from app.repositories.post_interactions_repository import PostInteractionsRepository
from app.repositories.post_repository import PostRepository
from app.repositories.subscriptions_repository import SubscriptionsRepository
from app.utils.normalization import normalize_handle


class PostInteractionService:
    """Business rules for user interactions with post entities."""

    def __init__(
        self,
        *,
        post_repository: PostRepository,
        subscriptions_repository: SubscriptionsRepository,
        post_interactions_repository: PostInteractionsRepository,
    ) -> None:
        self.post_repository = post_repository
        self.subscriptions_repository = subscriptions_repository
        self.post_interactions_repository = post_interactions_repository

    async def vote(
        self,
        *,
        current_user: dict[str, Any],
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
        value: int,
    ) -> PostInteractionResponse:
        """Register a like or dislike and keep entity counters in sync."""
        document = await self._resolve_interactable_post(
            current_user=current_user,
            scope=scope,
            handle_id=handle_id,
            post_type=post_type,
            post_id=post_id,
        )
        post_id = str(document["_id"])
        user_id = str(current_user["_id"])
        interaction, previous_value = await self.post_interactions_repository.upsert_vote(
            post_id=post_id,
            user_id=user_id,
            value=value,
        )

        if previous_value != value:
            await self.post_repository.apply_vote_delta(
                entity_type=post_type,
                post_id=post_id,
                previous_value=previous_value,
                new_value=value,
            )

        return self._build_response(
            interaction=interaction,
            entity_type=post_type,
            kind="vote",
        )

    async def delete_vote(
        self,
        *,
        current_user: dict[str, Any],
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
    ) -> None:
        """Remove a user's active vote and revert the related public counter."""
        document = await self._resolve_interactable_post(
            current_user=current_user,
            scope=scope,
            handle_id=handle_id,
            post_type=post_type,
            post_id=post_id,
        )
        post_id = str(document["_id"])
        user_id = str(current_user["_id"])
        previous_value = await self.post_interactions_repository.delete_vote(
            post_id=post_id,
            user_id=user_id,
        )

        if previous_value is not None:
            await self.post_repository.apply_vote_delta(
                entity_type=post_type,
                post_id=post_id,
                previous_value=previous_value,
                new_value=None,
            )

    async def repost(
        self,
        *,
        current_user: dict[str, Any],
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
    ) -> PostInteractionResponse:
        """Register an idempotent repost and update counters when needed."""
        document = await self._resolve_interactable_post(
            current_user=current_user,
            scope=scope,
            handle_id=handle_id,
            post_type=post_type,
            post_id=post_id,
        )
        post_id = str(document["_id"])
        user_id = str(current_user["_id"])
        interaction, became_active = (
            await self.post_interactions_repository.upsert_repost(
                post_id=post_id,
                user_id=user_id,
            )
        )

        if became_active:
            await self.post_repository.increment_reposts(
                entity_type=post_type,
                post_id=post_id,
            )

        return self._build_response(
            interaction=interaction,
            entity_type=post_type,
            kind="repost",
        )

    async def _resolve_interactable_post(
        self,
        *,
        current_user: dict[str, Any],
        scope: PostRouteScope,
        handle_id: str,
        post_type: PostEntityType,
        post_id: str,
    ) -> dict[str, Any]:
        """Resolve a public post route and ensure the user can interact with it."""
        owner = await self._resolve_owner(scope=scope, handle_id=handle_id)
        document = await self.post_repository.find_by_public_route(
            container_type=self.post_repository.owner_type_from_scope(scope),
            container_id=str(owner["_id"]),
            post_type=post_type,
            post_id=post_id,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Post item not found.",
            )

        if not await self._can_interact_with_post(document, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You cannot interact with this post.",
            )

        return document

    async def _resolve_owner(
        self,
        *,
        scope: PostRouteScope,
        handle_id: str,
    ) -> dict[str, Any]:
        if scope == "u":
            owner = await self.post_repository.find_user_by_handle(
                normalize_handle(handle_id)
            )
            detail = "User not found."
        else:
            owner = await self.post_repository.find_forum_by_forum_id(handle_id)
            detail = "Forum not found."

        if owner is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)

        return owner

    async def _can_interact_with_post(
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
        entity_type: PostEntityType | None = None,
        kind: str = "vote",
    ) -> PostInteractionResponse:
        """Return the persisted interaction state to keep clients synchronized."""
        return PostInteractionResponse(
            postId=str(interaction["postId"]),
            userId=str(interaction["userId"]),
            entityType=entity_type or interaction.get("entityType", "news"),
            kind=kind,
            value=int(interaction["value"]),
            createdAt=interaction["createdAt"],
            updatedAt=interaction["updatedAt"],
        )
"""Explore service: trends with their voices resolved to real users."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.mappers.user_mapper import build_listed_featured_source
from app.models.explore import Trend, TrendListResponse
from app.models.post import PostResponse
from app.repositories.trends_repository import TrendsRepository
from app.repositories.users_repository import UsersRepository
from app.services.post_service import PostService

TOP_TRENDS_TAB_ID = "for-you"


class ExploreService:
    """Read trends and resolve their `voices` handles to compact profiles."""

    def __init__(
        self,
        *,
        trends_repository: TrendsRepository,
        users_repository: UsersRepository,
        post_service: PostService,
    ) -> None:
        self.trends_repository = trends_repository
        self.users_repository = users_repository
        self.post_service = post_service

    async def list_trend_posts(
        self,
        *,
        trend_id: str,
        current_user: dict[str, Any],
        limit: int,
        cursor: str | None = None,
    ) -> PostResponse:
        """Return the posts shown in a trend detail (never empty if posts exist)."""
        document = await self.trends_repository.find_trend_by_id(trend_id)

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trend not found.",
            )

        pinned = document.get("postIds")

        return await self.post_service.list_topic_posts(
            topic=str(document.get("topic") or ""),
            seed=str(document["_id"]),
            pinned_post_ids=[str(post_id) for post_id in pinned]
            if isinstance(pinned, list)
            else [],
            current_user=current_user,
            limit=limit,
            cursor=cursor,
        )

    async def list_timelines(
        self,
        *,
        tab_id: str | None,
        limit: int,
    ) -> TrendListResponse:
        """Return trends grouped by tab (ordered by tab, then position)."""
        documents = await self.trends_repository.find_trends(tab_id=tab_id, limit=limit)

        return TrendListResponse(items=await self._build_trends(documents), limit=limit)

    async def list_top_trends(self, *, limit: int) -> TrendListResponse:
        """Return the most mentioned trends of the `for-you` tab."""
        documents = await self.trends_repository.find_top_trends(
            tab_id=TOP_TRENDS_TAB_ID,
            limit=limit,
        )

        return TrendListResponse(items=await self._build_trends(documents), limit=limit)

    async def _build_trends(self, documents: list[dict[str, Any]]) -> list[Trend]:
        handles = sorted(
            {
                self._normalize_handle(voice)
                for document in documents
                for voice in self._voices_of(document)
            }
            - {""}
        )
        users_by_handle = await self.users_repository.find_active_by_handles(handles)
        trends: list[Trend] = []

        for document in documents:
            voices = []

            for voice in self._voices_of(document):
                user_doc = users_by_handle.get(self._normalize_handle(voice))
                featured_source = (
                    build_listed_featured_source(user_doc) if user_doc else None
                )

                if featured_source is not None:
                    voices.append(featured_source)

            trends.append(
                Trend.model_validate(
                    {
                        "_id": str(document["_id"]),
                        "tabId": str(document.get("tabId") or ""),
                        "order": int(document.get("order") or 0),
                        "topic": str(document.get("topic") or ""),
                        "description": str(document.get("description") or ""),
                        "media": document.get("media"),
                        "mediaAlt": document.get("mediaAlt"),
                        "mentionsCount": document.get("mentionsCount"),
                        "mentionsUnit": document.get("mentionsUnit"),
                        "activityLabel": document.get("activityLabel"),
                        "voices": voices,
                    }
                )
            )

        return trends

    @staticmethod
    def _voices_of(document: dict[str, Any]) -> list[str]:
        voices = document.get("voices")

        if not isinstance(voices, list):
            return []

        return [voice for voice in voices if isinstance(voice, str)]

    @staticmethod
    def _normalize_handle(value: str) -> str:
        return value.strip().lstrip("@").lower()

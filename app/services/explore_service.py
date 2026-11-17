"""Explore service: trends with their voices resolved to real users."""

from __future__ import annotations

from typing import Any

from app.mappers.user_mapper import build_listed_featured_source
from app.models.explore import Trend, TrendListResponse
from app.repositories.trends_repository import TrendsRepository
from app.repositories.users_repository import UsersRepository

TOP_TRENDS_TAB_ID = "for-you"


class ExploreService:
    """Read trends and resolve their `voices` handles to compact profiles."""

    def __init__(
        self,
        *,
        trends_repository: TrendsRepository,
        users_repository: UsersRepository,
    ) -> None:
        self.trends_repository = trends_repository
        self.users_repository = users_repository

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

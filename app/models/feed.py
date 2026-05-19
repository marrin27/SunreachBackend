from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


FeedSource = Literal["users", "forums"]
FeedEntityType = Literal["news", "opinion"]


class FeedAuthorSummary(BaseModel):
    id: str = Field(alias="_id")
    displayName: str
    handle: str
    initials: str
    avatarUrl: str | None = None
    avatarColor: str = "#64748b"
    isVerified: bool = False


class FeedForumSummary(BaseModel):
    id: str = Field(alias="_id")
    title: str
    routeSlug: str
    bannerUrl: str | None = None
    bannerAlt: str | None = None


class FeedItem(BaseModel):
    entityType: FeedEntityType
    entityId: str
    newsedAt: str
    entity: dict[str, Any]
    author: FeedAuthorSummary | None = None
    forum: FeedForumSummary | None = None


class FeedResponse(BaseModel):
    items: list[FeedItem]
    nextCursor: str | None = None
    hasMore: bool
    limit: int
    source: FeedSource
    types: list[FeedEntityType]
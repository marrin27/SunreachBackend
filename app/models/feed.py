"""Public API models for unified feed documents."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

FeedSource = Literal["global", "users", "forums"]
FeedEntityType = Literal["news", "opinion"]
FeedRouteScope = Literal["u", "f"]
FeedVisibilityScope = Literal["global", "followers", "forum"]
FeedContainerType = Literal["user", "forum"]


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


class FeedContainer(BaseModel):
    type: FeedContainerType
    id: str


class FeedVisibility(BaseModel):
    scope: FeedVisibilityScope


class FeedStats(BaseModel):
    comments: int = 0
    dislikes: int = 0
    likes: int = 0
    reposts: int = 0
    views: int = 0


class FeedCreateRequest(BaseModel):
    """Request body used to create a unified feed document."""

    type: FeedEntityType
    text: str
    container: FeedContainer
    visibility: FeedVisibility
    attachments: dict[str, Any] = Field(
        default_factory=lambda: {"links": [], "media": []}
    )
    newsData: dict[str, Any] | None = None
    opinionData: dict[str, Any] | None = None
    status: str = "published"
    publishedAt: datetime | None = None


class FeedItem(BaseModel):
    """Public envelope for one feed document."""

    model_config = ConfigDict(populate_by_name=True)

    entityType: FeedEntityType
    entityId: str
    publicId: str
    publishedAt: str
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


class FeedDetailResponse(BaseModel):
    item: FeedItem
    parentComments: list[FeedComment] = Field(default_factory=list)
    parentCommentsLimit: int = 10
    parentCommentsNextCursor: str | None = None
    hasMoreParentComments: bool = False


class FeedCommentsPageResponse(BaseModel):
    items: list[FeedComment]
    nextCursor: str | None = None
    hasMore: bool
    limit: int
    parentComment: str | None = None


class FeedComment(BaseModel):
    """Top-level or nested feed comment returned by comment endpoints."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    feedId: str
    authorId: str
    parentComment: str | None = None
    text: str
    attachments: dict[str, Any] = Field(default_factory=lambda: {"links": [], "media": []})
    likes: int = 0
    dislikes: int = 0
    intent: str | None = None
    isVerified: bool | None = None
    mode: str | None = None
    positionId: str | None = None
    createdAt: datetime
    updatedAt: datetime


class ForumListResponse(BaseModel):
    """Forum summaries returned for the authenticated user's memberships."""

    items: list[FeedForumSummary]
    count: int

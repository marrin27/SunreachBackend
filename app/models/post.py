"""Public API models for unified post documents."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

PostSource = Literal["global", "users", "forums"]
PostEntityType = Literal["news", "opinion"]
PostRouteScope = Literal["u", "f"]
PostVisibilityScope = Literal["global", "followers", "forum"]
PostContainerType = Literal["user", "forum"]


class PostAuthorSummary(BaseModel):
    id: str = Field(alias="_id")
    displayName: str
    handle: str
    initials: str
    avatarUrl: str | None = None
    avatarColor: str = "#64748b"
    isVerified: bool = False


class PostForumSummary(BaseModel):
    id: str = Field(alias="_id")
    title: str
    routeSlug: str
    bannerUrl: str | None = None
    bannerAlt: str | None = None


class ForumUserSummary(BaseModel):
    """Minimal public profile of a forum creator or member."""

    id: str
    handle: str
    displayName: str
    avatarUrl: str | None = None


class ForumMemberResponse(ForumUserSummary):
    """One active forum member with their role."""

    role: Literal["admin", "moderator", "member"] = "member"
    memberSince: datetime | None = None


class ForumResponse(PostForumSummary):
    """Public forum data plus the requester's membership state.

    `members` is a preview in list, discovery and search responses and the
    fuller roster in the single-forum response. `memberCount` stays the
    forum's stored counter, which can exceed the members returned.
    """

    description: str = ""
    memberCount: int | None = None
    isMember: bool = False
    myRole: Literal["admin", "moderator", "member"] | None = None
    createdAt: datetime | None = None
    createdBy: ForumUserSummary | None = None
    discussionCount: int | None = None
    tabs: list[str] = Field(default_factory=list)
    rules: list[str] = Field(default_factory=list)
    bannedHandles: list[str] = Field(default_factory=list)
    members: list[ForumMemberResponse] = Field(default_factory=list)


class PostContainer(BaseModel):
    type: PostContainerType
    id: str


class PostVisibility(BaseModel):
    scope: PostVisibilityScope


class PostStats(BaseModel):
    comments: int = 0
    dislikes: int = 0
    likes: int = 0
    reposts: int = 0
    views: int = 0


class PostCreateRequest(BaseModel):
    """Request body used to create a unified post document."""

    type: PostEntityType
    text: str
    container: PostContainer
    visibility: PostVisibility
    attachments: dict[str, Any] = Field(
        default_factory=lambda: {"links": [], "media": []}
    )
    newsData: dict[str, Any] | None = None
    opinionData: dict[str, Any] | None = None
    status: str = "published"
    publishedAt: datetime | None = None


class PostItem(BaseModel):
    """Public envelope for one post document."""

    model_config = ConfigDict(populate_by_name=True)

    entityType: PostEntityType
    entityId: str
    publicId: str
    publishedAt: str
    entity: dict[str, Any]
    author: PostAuthorSummary | None = None
    forum: PostForumSummary | None = None


class PostResponse(BaseModel):
    items: list[PostItem]
    nextCursor: str | None = None
    hasMore: bool
    limit: int
    source: PostSource
    types: list[PostEntityType]


class PostDetailResponse(BaseModel):
    item: PostItem
    parentComments: list[PostComment] = Field(default_factory=list)
    parentCommentsLimit: int = 10
    parentCommentsNextCursor: str | None = None
    hasMoreParentComments: bool = False


class PostCommentsPageResponse(BaseModel):
    items: list[PostComment]
    nextCursor: str | None = None
    hasMore: bool
    limit: int
    parentComment: str | None = None


class PostComment(BaseModel):
    """Top-level or nested post comment returned by comment endpoints."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    postId: str
    authorId: str
    author: PostAuthorSummary | None = None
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
    # Reply preview, filled only for top-level comments: the first replies plus the
    # cursor to fetch the rest from the comment replies endpoint.
    replies: list[PostComment] = Field(default_factory=list)
    repliesLimit: int = 0
    # Total replies of the thread, so clients can show the real count while only
    # the first page of replies is loaded.
    repliesCount: int = 0
    repliesNextCursor: str | None = None
    hasMoreReplies: bool = False


PostComment.model_rebuild()


class ForumListResponse(BaseModel):
    """Forum summaries returned by the forum list, discovery and search endpoints."""

    items: list[ForumResponse]
    count: int
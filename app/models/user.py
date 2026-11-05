from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.models.post import PostItem

"""Public user profile models used by the API responses."""

class ProfileStats(BaseModel):
    """Public-facing counts of user relationships and content statistics."""

    following: int = Field(default=0, ge=0)
    followers: int = Field(default=0, ge=0)
    news: int = Field(default=0, ge=0)
    highlights: int = Field(default=0, ge=0)


class PublicUserProfile(BaseModel):
    """Schema for the public user profile returned by the API."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    displayName: str
    handle: str
    initials: str
    avatarUrl: str | None = None
    isVerified: bool = False
    avatarColor: str = "#2563eb"
    coverImage: str | None = None
    coverAlt: str | None = None
    bio: str | None = None
    location: str | None = None
    website: str | None = None
    joined: str | None = None
    stats: ProfileStats = Field(default_factory=ProfileStats)
    reputation: int = 0
    highlights: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class FeaturedSource(BaseModel):
    """Compact public profile shown in featured-source lists."""

    id: str
    handle: str
    displayName: str
    initials: str
    avatarUrl: str | None = None
    bio: str = ""


class UserDetailResponse(BaseModel):
    """Public user profile with a bounded preview of recent news."""

    user: PublicUserProfile
    recentNews: list[PostItem]
    hasMoreNews: bool
    recentNewsLimit: int


class UserListResponse(BaseModel):
    """Public profiles returned by a user list endpoint."""

    items: list[PublicUserProfile]
    count: int
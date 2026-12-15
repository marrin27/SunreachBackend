from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.user import FeaturedSource


class ListVisibility(StrEnum):
    PUBLIC = "public"
    PRIVATE = "private"


ListSortCriteria = Literal[
    "recent",
    "oldest",
    "addedRecent",
    "addedFirst",
    "popular",
    "manual",
]


class ListCreateRequest(BaseModel):
    name: str
    description: str = ""
    visibility: ListVisibility = ListVisibility.PRIVATE
    defaultSort: ListSortCriteria = "manual"


class ListUpdateRequest(BaseModel):
    """Partial update: only the fields sent are changed, and at least one is required."""

    name: str | None = None
    description: str | None = None
    visibility: ListVisibility | None = None
    defaultSort: ListSortCriteria | None = None

    @field_validator("name")
    @classmethod
    def _name_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("name must not be blank")
        return stripped

    @field_validator("description")
    @classmethod
    def _strip_description(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else value

    @model_validator(mode="after")
    def _require_at_least_one_field(self) -> "ListUpdateRequest":
        if not self.model_fields_set or all(
            getattr(self, field) is None for field in self.model_fields_set
        ):
            raise ValueError("at least one field must be provided")
        return self


class ListResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    name: str
    description: str
    visibility: ListVisibility
    defaultSort: ListSortCriteria
    preview: dict[str, Any] | None = Field(
        default=None,
        description="The same post payload returned as items[].post by the list posts endpoint.",
    )
    newsCount: int = Field(
        default=0,
        description="Number of currently available posts attached to this list.",
    )
    createdByUserId: str
    createdBy: FeaturedSource | None = Field(
        default=None,
        description="Public identity of the list creator, inlined to avoid client hydration.",
    )
    createdAt: datetime
    updatedAt: datetime | None = None


class ListPageResponse(BaseModel):
    items: list[ListResponse]
    count: int


class ListPostPositionUpdateRequest(BaseModel):
    position: float


class ListPostItemResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(alias="_id")
    listId: str
    postId: str
    addedAt: datetime
    position: float
    post: dict[str, Any] | None = None


class ListPostsPageResponse(BaseModel):
    items: list[ListPostItemResponse]
    count: int
    limit: int
    skip: int
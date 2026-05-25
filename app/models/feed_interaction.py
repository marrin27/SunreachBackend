from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.feed import FeedEntityType


VoteValue = Literal[-1, 1]


class VoteRequest(BaseModel):
    value: VoteValue = Field(description="1 for like, -1 for dislike.")


class FeedInteractionResponse(BaseModel):
    postId: str
    userId: str
    entityType: FeedEntityType
    kind: Literal["vote", "repost"]
    value: int
    createdAt: datetime
    updatedAt: datetime

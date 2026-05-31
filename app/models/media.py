from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


MediaStatus = Literal["ready", "deleted"]


class MediaResponse(BaseModel):
    id: str
    original_filename: str
    content_type: str
    size_bytes: int = Field(ge=0)
    sha256: str
    url: str
    status: MediaStatus
    created_at: datetime

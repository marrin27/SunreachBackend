from __future__ import annotations

"""Authentication request and response models."""

from typing import Literal

from pydantic import BaseModel, Field

from app.models.user import PublicUserProfile


class LoginRequest(BaseModel):
    identifier: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Email address, handle without @, or handle with @.",
        examples=["@BilbaoVigilante"],
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=256,
        description="User password.",
    )


class LoginResponse(BaseModel):
    accessToken: str
    tokenType: Literal["bearer"] = "bearer"
    expiresIn: int
    user: PublicUserProfile
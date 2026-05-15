from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.models.user import PublicUserProfile


class LoginRequest(BaseModel):
    identifier: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Email, handle sin @ o handle con @.",
        examples=["@BilbaoVigilante"],
    )

    password: str = Field(
        ...,
        min_length=8,
        max_length=256,
        description="Contraseña del usuario.",
    )


class LoginResponse(BaseModel):
    accessToken: str
    tokenType: Literal["bearer"] = "bearer"
    expiresIn: int
    user: PublicUserProfile
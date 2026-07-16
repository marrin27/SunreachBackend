"""Authentication request and response models."""

from __future__ import annotations

from typing import Literal

from email_validator import EmailNotValidError, validate_email
from pydantic import BaseModel, Field, field_validator

from app.models.user import PublicUserProfile


class LoginRequest(BaseModel):
    identifier: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Email address, handle without @, or handle with @.",
        examples=["@BilbaoVigilante", "user@email.com", "BilbaoVigilante"],
    )

    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        """Normalize login identifiers while preserving handle input."""
        if "@" in value and not value.startswith("@"):
            try:
                valid_email = validate_email(value, check_deliverability=False)
                return valid_email.normalized
            except EmailNotValidError as exc:
                raise ValueError(f"Invalid email: {str(exc)}") from exc

        return value

    password: str = Field(
        ...,
        min_length=8,
        max_length=256,
        description="User password.",
    )

    remember: bool = Field(
        default=True,
        description="Whether the refresh-token cookie should persist beyond the browser session.",
    )


class AccessTokenResponse(BaseModel):
    """Public response shape returned to the client. Never includes the refresh token."""

    accessToken: str
    tokenType: Literal["bearer"] = "bearer"
    expiresIn: int


class LoginResponse(AccessTokenResponse):
    user: PublicUserProfile


class RefreshTokenResponse(AccessTokenResponse):
    pass


class LogoutResponse(BaseModel):
    message: str
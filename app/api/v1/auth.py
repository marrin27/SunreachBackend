"""Authentication and session endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status

from app.dependencies.auth import get_current_public_user
from app.dependencies.services import get_auth_service
from app.models.auth import LoginRequest, LoginResponse, LogoutResponse, RefreshTokenResponse
from app.models.user import PublicUserProfile
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=LoginResponse,
    status_code=status.HTTP_200_OK,
)
async def login(
    payload: LoginRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> LoginResponse:
    """Authenticate a user and issue a fresh token pair."""
    result = await auth_service.login(payload, response)

    return result
   

@router.post(
    "/refresh",
    response_model=RefreshTokenResponse,
    status_code=status.HTTP_200_OK,
)
async def refresh_token(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias="refreshToken"),
    auth_service: AuthService = Depends(get_auth_service),
) -> RefreshTokenResponse:
    """Rotate a valid refresh-token cookie and return a new access token."""
    if refresh_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token.",
        )

    result = await auth_service.refresh(refresh_token, response)


    return result


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
)
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias="refreshToken"),
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    """Revoke the refresh token carried by the cookie and clear it."""
    result = await auth_service.logout(refresh_token, response)
    return result


@router.get(
    "/me",
    response_model=PublicUserProfile,
    status_code=status.HTTP_200_OK,
)
async def get_me(
    current_user: PublicUserProfile = Depends(get_current_public_user),
) -> PublicUserProfile:
    """Return the public profile for the authenticated user."""
    return current_user
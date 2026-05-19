from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.dependencies.auth import get_current_public_user
from app.dependencies.services import get_auth_service
from app.models.auth import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
)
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
    auth_service: AuthService = Depends(get_auth_service),
) -> LoginResponse:
    return await auth_service.login(payload)


@router.post(
    "/refresh",
    response_model=RefreshTokenResponse,
    status_code=status.HTTP_200_OK,
)
async def refresh_token(
    payload: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> RefreshTokenResponse:
    return await auth_service.refresh(payload)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    status_code=status.HTTP_200_OK,
)
async def logout(
    payload: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> LogoutResponse:
    return await auth_service.logout(payload)


@router.get(
    "/me",
    response_model=PublicUserProfile,
    status_code=status.HTTP_200_OK,
)
async def get_me(
    current_user: PublicUserProfile = Depends(get_current_public_user),
) -> PublicUserProfile:
    return current_user
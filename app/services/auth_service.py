from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, Response, status
from jwt.exceptions import InvalidTokenError

from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_access_token_expire_seconds,
    get_refresh_token_expire_seconds,
    hash_refresh_token,
    verify_password,
)
from app.mappers.user_mapper import build_public_user_profile
from app.models.auth import (
    LoginRequest,
    LoginResponse,
    LogoutResponse,
    RefreshTokenResponse,
)
from app.repositories.refresh_tokens_repository import RefreshTokensRepository
from app.repositories.users_repository import UsersRepository

"""Authentication service layer for validating users and issuing access tokens."""

REFRESH_COOKIE_NAME = "refreshToken"
REFRESH_COOKIE_PATH = "/api/v1/auth"

def _as_utc_aware(value: datetime) -> datetime:
    """Treat MongoDB naive datetimes as UTC before comparing expirations."""
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        return value.replace(tzinfo=UTC)

    return value.astimezone(UTC)


class AuthService:
    """Authenticate users and manage refresh-token rotation and revocation."""

    def __init__(
        self,
        *,
        users_repository: UsersRepository,
        refresh_tokens_repository: RefreshTokensRepository,
    ) -> None:
        self.users_repository = users_repository
        self.refresh_tokens_repository = refresh_tokens_repository


    async def login(self, payload: LoginRequest, response: Response) -> dict[str, Any]:
        """Validate credentials and issue a fresh token pair for the user."""
        user_doc = await self.users_repository.find_by_identifier(payload.identifier)

        if user_doc is None:
            # Run the same expensive password hash verification as for a real
            # account so unknown identifiers are harder to distinguish by timing.
            verify_password(payload.password, DUMMY_PASSWORD_HASH)
            raise self._invalid_credentials_exception()

        stored_hash = self._get_password_hash(user_doc)

        if not verify_password(payload.password, stored_hash):
            raise self._invalid_credentials_exception()

        if not user_doc.get("isActive", True):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled.",
            )

        token_pair = await self._create_and_store_token_pair(
            user_doc,
            remember=payload.remember,
        )

        result= {
            **token_pair,
            "expiresIn": get_access_token_expire_seconds(),
            "refreshExpiresIn": get_refresh_token_expire_seconds(),
            "user": build_public_user_profile(user_doc),
        }
        
        # Keep the refresh token out of the JSON response; clients receive it
        # only through the HttpOnly cookie set below.
        self._set_refresh_cookie(
            response,
            refresh_token=result["refreshToken"],
            max_age=result["refreshExpiresIn"],
            remember=payload.remember,
        )
        
        return LoginResponse(
            accessToken=result["accessToken"],
            expiresIn=result["expiresIn"],
            user=result["user"],
        )
    

    async def refresh(self, refresh_token: str, response: Response) -> dict[str, Any]:
        """Rotate a valid refresh token and revoke the previous token."""
        try:
            token_payload = decode_token(
                refresh_token,
                expected_type="refresh",
            )
        except InvalidTokenError as err:
            raise self._invalid_refresh_token_exception() from err

        user_id = token_payload["sub"]
        token_jti = token_payload["jti"]
        family_id = token_payload.get("familyId")

        # Refresh-token families are the unit of reuse revocation, so a token
        # without a family cannot safely participate in the rotation lifecycle.
        if not isinstance(family_id, str) or not family_id:
            raise self._invalid_refresh_token_exception()

        # A valid signature alone does not prove this token is still active.
        # Match its hash and identity claims to the persisted record first.
        token_hash = hash_refresh_token(refresh_token)

        stored_token = await self.refresh_tokens_repository.find_by_token_hash(
            token_hash
        )

        if stored_token is None:
            raise self._invalid_refresh_token_exception()

        if stored_token.get("userId") != user_id:
            raise self._invalid_refresh_token_exception()

        if stored_token.get("jti") != token_jti:
            raise self._invalid_refresh_token_exception()

        if stored_token.get("familyId") != family_id:
            raise self._invalid_refresh_token_exception()

        if stored_token.get("revokedAt") is not None:
            # A consumed token being presented again indicates possible theft;
            # invalidate every remaining token issued from the same login.
            await self.refresh_tokens_repository.revoke_family(
                family_id=family_id,
                reason="reuse_detected",
            )

            raise self._invalid_refresh_token_exception()

        # Check the persisted expiry as well as the JWT expiry; database
        # datetimes may be naive, so normalize them before comparing to UTC.
        expires_at = stored_token.get("expiresAt")

        if not isinstance(expires_at, datetime):
            raise self._invalid_refresh_token_exception()

        if _as_utc_aware(expires_at) <= datetime.now(UTC):
            await self.refresh_tokens_repository.revoke_by_token_hash(
                token_hash=token_hash,
                reason="expired",
            )

            raise self._invalid_refresh_token_exception()

        # Check current account state; the JWT subject alone cannot establish
        # that the account is still allowed to continue this session.
        user_doc = await self.users_repository.find_by_id(user_id)

        if user_doc is None:
            raise self._invalid_refresh_token_exception()

        if not user_doc.get("isActive", True):
            # Disable the whole session family when its account is disabled.
            await self.refresh_tokens_repository.revoke_family(
                family_id=family_id,
                reason="inactive_user",
            )

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled.",
            )

        remember = bool(stored_token.get("remember", True))

        # Keep the replacement in the same family for replay detection and
        # preserve the original persistent-vs-session cookie choice.
        token_pair = await self._create_and_store_token_pair(
            user_doc,
            family_id=family_id,
            remember=remember,
        )

        # Persist the replacement before revoking its predecessor so a storage
        # failure cannot invalidate the only usable refresh token.
        await self.refresh_tokens_repository.revoke_by_token_hash(
            token_hash=token_hash,
            reason="rotated",
            replaced_by_jti=token_pair["refreshJti"],
        )

        result ={
            **token_pair,
            "expiresIn": get_access_token_expire_seconds(),
            "refreshExpiresIn": get_refresh_token_expire_seconds(),
            "remember": remember,
        }
        
        self._set_refresh_cookie(
            response,
            refresh_token=result["refreshToken"],
            max_age=result["refreshExpiresIn"],
            remember=result["remember"],
        )

        return RefreshTokenResponse(
            accessToken=result["accessToken"],
            expiresIn=result["expiresIn"],
        )

    async def logout(self, refresh_token: str | None, response: Response) -> LogoutResponse:
        """Revoke a refresh token if present and valid, returning an idempotent response."""
        # Treat absent and invalid cookies alike so logout is idempotent and
        # does not disclose whether a supplied token was valid.
        if not refresh_token:
            return LogoutResponse(message="Session closed.")

        try:
            decode_token(
                refresh_token,
                expected_type="refresh",
            )
        except InvalidTokenError:
            return LogoutResponse(message="Session closed.")

        token_hash = hash_refresh_token(refresh_token)

        await self.refresh_tokens_repository.revoke_by_token_hash(
            token_hash=token_hash,
            reason="logout",
        )
        
        self._clear_refresh_cookie(response)

        return LogoutResponse(message="Session closed.")

    async def _create_and_store_token_pair(
        self,
        user_doc: dict[str, Any],
        family_id: str | None = None,
        remember: bool = True,
    ) -> dict[str, Any]:
        """Issue a new access/refresh pair and persist the refresh token hash."""
        user_id = str(user_doc["_id"])

        access_token, access_jti, access_expires_at = create_access_token(
            user_id=user_id,
            handle=user_doc.get("handle"),
        )

        refresh_token, refresh_jti, refresh_family_id, refresh_expires_at = (
            create_refresh_token(
                user_id=user_id,
                family_id=family_id,
            )
        )

        # Persist only the HMAC digest so a database read cannot replay the
        # secret; return the raw token only for the caller's HttpOnly cookie.
        await self.refresh_tokens_repository.create(
            user_id=user_id,
            jti=refresh_jti,
            family_id=refresh_family_id,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=refresh_expires_at,
            remember=remember,
        )

        return {
            "accessToken": access_token,
            "accessJti": access_jti,
            "accessExpiresAt": access_expires_at,
            "refreshToken": refresh_token,
            "refreshJti": refresh_jti,
            "refreshFamilyId": refresh_family_id,
            "refreshExpiresAt": refresh_expires_at,
        }
        
        
    @staticmethod
    def _get_password_hash(user_doc: dict[str, Any]) -> str | None:
        """Extract the password hash from a user document using common key names."""
        return (
            user_doc.get("passwordHash")
            or user_doc.get("password_hash")
            or user_doc.get("hashedPassword")
            or user_doc.get("hashed_password")
        )

    @staticmethod
    def _invalid_credentials_exception() -> HTTPException:
        """Create a standardized HTTPException for invalid login attempts."""
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    @staticmethod
    def _invalid_refresh_token_exception() -> HTTPException:
        """Create a standardized HTTPException for refresh-token failures."""
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    @staticmethod
    def _set_refresh_cookie(
        response: Response,
        *,
        refresh_token: str,
        max_age: int,
        remember: bool,
    ) -> None:
        """Attach the refresh token as an httpOnly cookie. Never exposed to JS."""
        # Omitting max_age makes a non-remembered token a browser-session cookie.
        response.set_cookie(
            key=REFRESH_COOKIE_NAME,
            value=refresh_token,
            max_age=max_age if remember else None,
            path=REFRESH_COOKIE_PATH,
            httponly=True,
            secure=True,
            samesite="lax",
        )

    @staticmethod
    def _clear_refresh_cookie(response: Response) -> None:
        """Expire the refresh-token cookie on logout."""
        # Deletion must target the same cookie path used when it was issued.
        response.delete_cookie(key=REFRESH_COOKIE_NAME, path=REFRESH_COOKIE_PATH)


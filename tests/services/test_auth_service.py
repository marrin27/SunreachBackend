
from fastapi import Response

from app.core.security import create_refresh_token, hash_password
from app.models.auth import LoginRequest
from app.services.auth_service import AuthService


class FakeUsersRepository:
    def __init__(self, user_doc=None):
        self.user_doc = user_doc
        self.calls = []

    async def find_by_identifier(self, identifier):
        self.calls.append(("find_by_identifier", identifier))
        return self.user_doc

    async def find_by_id(self, user_id):
        self.calls.append(("find_by_id", user_id))
        return self.user_doc


class FakeRefreshTokensRepository:
    def __init__(self, stored_token=None):
        self.stored_token = stored_token
        self.created = []
        self.revoked = []

    async def create(self, **kwargs):
        self.created.append(kwargs)

    async def find_by_token_hash(self, token_hash):
        return self.stored_token

    async def revoke_by_token_hash(self, **kwargs):
        self.revoked.append(kwargs)

    async def revoke_family(self, **kwargs):
        self.revoked.append(kwargs)


async def test_login_success_returns_user_profile_and_persists_tokens():
    user_doc = {
        "_id": "user-1",
        "handle": "reader",
        "passwordHash": hash_password("secret1234"),
        "isActive": True,
    }
    users_repository = FakeUsersRepository(user_doc=user_doc)
    refresh_tokens_repository = FakeRefreshTokensRepository()
    service = AuthService(
        users_repository=users_repository,
        refresh_tokens_repository=refresh_tokens_repository,
    )

    http_response = Response()
    response = await service.login(
        LoginRequest(identifier="reader@example.com", password="secret1234"),
        http_response,
    )

    assert response.accessToken
    assert response.user.id == "user-1"
    assert response.user.handle == "reader"
    assert refresh_tokens_repository.created[0]["user_id"] == "user-1"
    assert "refreshToken=" in http_response.headers["set-cookie"]


async def test_refresh_rotates_token_and_revokes_previous_one():
    refresh_token, jti, family_id, expires_at = create_refresh_token(
        user_id="user-1",
        family_id="family-1",
    )
    # The stored record supplies the exact jti/family pair that rotation must revoke and extend.
    users_repository = FakeUsersRepository(
        user_doc={"_id": "user-1", "handle": "reader", "isActive": True}
    )
    refresh_tokens_repository = FakeRefreshTokensRepository(
        stored_token={
            "userId": "user-1",
            "jti": jti,
            "familyId": family_id,
            "expiresAt": expires_at,
            "revokedAt": None,
        }
    )
    service = AuthService(
        users_repository=users_repository,
        refresh_tokens_repository=refresh_tokens_repository,
    )

    http_response = Response()
    response = await service.refresh(refresh_token, http_response)

    assert response.accessToken
    assert refresh_tokens_repository.revoked[0]["reason"] == "rotated"
    assert refresh_tokens_repository.created[0]["family_id"] == family_id
    assert "refreshToken=" in http_response.headers["set-cookie"]


async def test_logout_invalid_token_is_idempotent():
    service = AuthService(
        users_repository=FakeUsersRepository(),
        refresh_tokens_repository=FakeRefreshTokensRepository(),
    )

    response = await service.logout("not-a-valid-token-123", Response())

    assert response.message == "Session closed."
    assert service.refresh_tokens_repository.revoked == []

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core.security import create_access_token
from app.dependencies.auth import (
    get_current_public_user,
    get_current_user_document,
    get_optional_current_user_document,
)


class FakeUsersRepository:
    def __init__(self, user_doc):
        self.user_doc = user_doc
        self.requested_user_id = None

    async def find_by_id(self, user_id: str):
        self.requested_user_id = user_id
        return self.user_doc


def bearer(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


@pytest.mark.asyncio
async def test_get_current_user_document_returns_active_user():
    token, _, _ = create_access_token(user_id="user-1")
    repository = FakeUsersRepository({"_id": "user-1", "isActive": True})

    user_doc = await get_current_user_document(
        credentials=bearer(token),
        users_repository=repository,
    )

    assert user_doc == {"_id": "user-1", "isActive": True}
    assert repository.requested_user_id == "user-1"


@pytest.mark.asyncio
async def test_get_current_user_document_rejects_missing_credentials():
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user_document(
            credentials=None,
            users_repository=FakeUsersRepository(None),
        )

    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_get_current_user_document_rejects_disabled_user():
    token, _, _ = create_access_token(user_id="user-1")

    with pytest.raises(HTTPException) as exc_info:
        await get_current_user_document(
            credentials=bearer(token),
            users_repository=FakeUsersRepository({"_id": "user-1", "isActive": False}),
        )

    assert exc_info.value.status_code == 403


@pytest.mark.asyncio
async def test_get_optional_current_user_document_ignores_invalid_token():
    user_doc = await get_optional_current_user_document(
        credentials=bearer("not-a-token"),
        users_repository=FakeUsersRepository({"_id": "user-1"}),
    )

    assert user_doc is None


@pytest.mark.asyncio
async def test_get_current_public_user_maps_document():
    profile = await get_current_public_user(
        current_user_doc={
            "_id": "user-1",
            "displayName": "Reader One",
            "handle": "reader",
        }
    )

    assert profile.id == "user-1"
    assert profile.handle == "@reader"

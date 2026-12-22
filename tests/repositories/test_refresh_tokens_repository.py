from datetime import UTC, datetime

from app.repositories.refresh_tokens_repository import RefreshTokensRepository


class FakeInsertOneResult:
    inserted_id = "inserted-token-id"


class FakeRefreshTokensCollection:
    def __init__(self):
        self.inserted_document = None
        self.find_one_query = None
        self.update_one_call = None
        self.update_many_call = None

    async def insert_one(self, document):
        self.inserted_document = document
        return FakeInsertOneResult()

    async def find_one(self, query):
        self.find_one_query = query
        return {"_id": query["_id"], **self.inserted_document}

    async def update_one(self, query, update):
        self.update_one_call = (query, update)

    async def update_many(self, query, update):
        self.update_many_call = (query, update)


async def test_create_stores_refresh_token_record():
    expires_at = datetime(2026, 8, 10, tzinfo=UTC)
    collection = FakeRefreshTokensCollection()
    repository = RefreshTokensRepository(collection)

    result = await repository.create(
        user_id="user-1",
        jti="refresh-jti",
        family_id="family-1",
        token_hash="hash-1",
        expires_at=expires_at,
    )

    assert collection.find_one_query == {"_id": "inserted-token-id"}
    assert result["userId"] == "user-1"
    assert result["jti"] == "refresh-jti"
    assert result["familyId"] == "family-1"
    assert result["tokenHash"] == "hash-1"
    assert result["expiresAt"] == expires_at
    assert result["revokedAt"] is None


async def test_revoke_by_token_hash_updates_only_active_token():
    collection = FakeRefreshTokensCollection()
    repository = RefreshTokensRepository(collection)

    await repository.revoke_by_token_hash(
        token_hash="hash-1",
        reason="rotated",
        replaced_by_jti="next-jti",
    )

    query, update = collection.update_one_call
    assert query == {
        "tokenHash": "hash-1",
        "revokedAt": None,
    }
    assert update["$set"]["reason"] == "rotated"
    assert update["$set"]["replacedByJti"] == "next-jti"
    assert update["$set"]["revokedAt"].tzinfo is not None


async def test_revoke_family_updates_active_family_tokens():
    collection = FakeRefreshTokensCollection()
    repository = RefreshTokensRepository(collection)

    await repository.revoke_family(family_id="family-1", reason="reuse_detected")

    query, update = collection.update_many_call
    assert query == {
        "familyId": "family-1",
        "revokedAt": None,
    }
    assert update["$set"]["reason"] == "reuse_detected"
    assert update["$set"]["revokedAt"].tzinfo is not None

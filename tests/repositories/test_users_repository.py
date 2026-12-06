from bson import ObjectId

from app.repositories.users_repository import UsersRepository


class FakeAsyncCursor:
    def __init__(self, documents):
        self.documents = iter(documents)
        self.sort_options = None
        self.limit_value = None

    def __aiter__(self):
        return self

    def sort(self, options):
        self.sort_options = options
        return self

    def limit(self, value):
        self.limit_value = value
        return self

    async def __anext__(self):
        try:
            return next(self.documents)
        except StopIteration as exc:
            raise StopAsyncIteration from exc


class FakeUsersCollection:
    def __init__(self, find_one_result=None, find_documents=None):
        self.find_one_result = find_one_result
        self.find_documents = find_documents or []
        self.last_find_one_query = None
        self.last_find_query = None
        self.cursor = FakeAsyncCursor(self.find_documents)

    async def find_one(self, query):
        self.last_find_one_query = query
        return self.find_one_result

    def find(self, query):
        self.last_find_query = query
        return self.cursor


async def test_find_by_identifier_uses_normalized_email_and_handle():
    collection = FakeUsersCollection(find_one_result={"_id": "user-1"})
    repository = UsersRepository(collection)

    result = await repository.find_by_identifier(" Test@Example.COM ")

    assert result == {"_id": "user-1"}
    assert collection.last_find_one_query == {
        "$or": [
            {
                "emailNormalized": {
                    "$regex": "^test@example\\.com$",
                    "$options": "i",
                }
            },
            {"handleNormalized": "test@example.com"},
        ]
    }


async def test_find_by_identifier_strips_leading_at_from_handle():
    collection = FakeUsersCollection(find_one_result={"_id": "user-1"})
    repository = UsersRepository(collection)

    result = await repository.find_by_identifier("@AgendaCultural")

    assert result == {"_id": "user-1"}
    assert collection.last_find_one_query["$or"][1] == {
        "handleNormalized": "agendacultural"
    }


async def test_find_by_id_checks_string_and_object_id_variants():
    object_id = ObjectId()
    collection = FakeUsersCollection(find_one_result={"_id": object_id})
    repository = UsersRepository(collection)

    result = await repository.find_by_id(str(object_id))

    assert result == {"_id": object_id}
    assert collection.last_find_one_query == {
        "$or": [
            {"_id": str(object_id)},
            {"_id": object_id},
        ]
    }


async def test_find_by_ids_preserves_requested_unique_order():
    user_1 = {"_id": "user-1"}
    user_2 = {"_id": "user-2"}
    # Return documents in the opposite order to verify restoration by requested ID.
    collection = FakeUsersCollection(find_documents=[user_2, user_1])
    repository = UsersRepository(collection)

    result = await repository.find_by_ids(["user-1", "user-2", "user-1"])

    assert result == [user_1, user_2]
    assert collection.last_find_query == {
        "_id": {"$in": ["user-1", "user-2"]},
        "isActive": {"$ne": False},
    }


async def test_find_by_ids_returns_empty_list_without_query_for_empty_input():
    collection = FakeUsersCollection()
    repository = UsersRepository(collection)

    result = await repository.find_by_ids([])

    assert result == []
    assert collection.last_find_query is None


async def test_find_featured_users_filters_inactive_and_limits_results():
    documents = [{"_id": "user-1", "handleNormalized": "reader"}]
    collection = FakeUsersCollection(find_documents=documents)
    repository = UsersRepository(collection)

    result = await repository.find_featured_users()

    assert result == documents
    assert collection.last_find_query == {
        "isActive": {"$ne": False},
        "handleNormalized": {"$type": "string", "$ne": ""},
    }
    assert collection.cursor.sort_options == [("reputation", -1), ("_id", 1)]
    assert collection.cursor.limit_value == 3


async def test_find_by_handle_accepts_visible_at_prefixed_handle():
    collection = FakeUsersCollection(find_one_result={"_id": "user-1"})
    repository = UsersRepository(collection)

    result = await repository.find_by_handle("@Reader")

    assert result == {"_id": "user-1"}
    assert collection.last_find_one_query == {"handleNormalized": "reader"}

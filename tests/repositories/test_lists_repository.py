from types import SimpleNamespace

from app.repositories.lists_repository import ListsRepository


class FakeCursor:
    def __init__(self, documents):
        self.documents = documents

    def __aiter__(self):
        return self._iterate()

    async def _iterate(self):
        for document in self.documents:
            yield document

    async def to_list(self, length=None):
        return self.documents


class FakeCollection:
    def __init__(
        self,
        documents=None,
        upserted_id="saved-list-1",
        deleted_count=1,
        max_position_document=None,
    ):
        self.documents = documents or []
        self.upserted_id = upserted_id
        self.deleted_count = deleted_count
        self.max_position_document = max_position_document
        self.calls = []

    def find(self, query, projection=None):
        self.calls.append(("find", query, projection))
        return FakeCursor(self.documents)

    async def find_one(self, query, sort=None):
        self.calls.append(("find_one", query, sort))
        return self.max_position_document

    async def update_one(self, query, update, upsert=False):
        self.calls.append(("update_one", query, update, upsert))
        # A null upserted_id represents an existing link, while a non-null ID represents a create.
        return SimpleNamespace(upserted_id=self.upserted_id)

    async def delete_one(self, query):
        self.calls.append(("delete_one", query))
        return SimpleNamespace(deleted_count=self.deleted_count)

    async def delete_many(self, query):
        self.calls.append(("delete_many", query))
        return SimpleNamespace(deleted_count=self.deleted_count)


async def test_saved_list_ids_are_read_from_saved_lists_collection():
    saved_lists_collection = FakeCollection([{"listId": "public-list"}])
    repository = ListsRepository(
        lists_collection=object(),
        saved_lists_collection=saved_lists_collection,
        list_posts_collection=object(),
    )

    saved_ids = await repository.find_saved_list_ids_for_user("user-1")

    assert saved_ids == ["public-list"]
    assert saved_lists_collection.calls == [
        ("find", {"userId": "user-1"}, {"listId": 1})
    ]


async def test_saved_list_insert_uses_unique_link_fields_and_reports_creation():
    saved_lists_collection = FakeCollection()
    repository = ListsRepository(
        lists_collection=object(),
        saved_lists_collection=saved_lists_collection,
        list_posts_collection=object(),
    )
    document = {
        "_id": "saved-list-1",
        "listId": "public-list",
        "savedAt": "2026-11-07T22:00:00+00:00",
        "userId": "user-1",
    }

    created = await repository.insert_saved_list(document)

    assert created is True
    assert saved_lists_collection.calls == [
        (
            "update_one",
            {"listId": "public-list", "userId": "user-1"},
            {"$setOnInsert": document},
            True,
        )
    ]


async def test_saved_list_insert_reports_existing_link():
    saved_lists_collection = FakeCollection(upserted_id=None)
    repository = ListsRepository(
        lists_collection=object(),
        saved_lists_collection=saved_lists_collection,
        list_posts_collection=object(),
    )

    created = await repository.insert_saved_list(
        {
            "_id": "new-id",
            "listId": "public-list",
            "savedAt": "2026-11-07T22:00:00+00:00",
            "userId": "user-1",
        }
    )

    assert created is False


async def test_delete_saved_list_removes_only_the_current_users_link():
    saved_lists_collection = FakeCollection()
    repository = ListsRepository(
        lists_collection=object(),
        saved_lists_collection=saved_lists_collection,
        list_posts_collection=object(),
    )

    deleted = await repository.delete_saved_list("public-list", "user-1")

    assert deleted == 1
    assert saved_lists_collection.calls == [
        ("delete_one", {"listId": "public-list", "userId": "user-1"})
    ]


async def test_delete_list_cleans_post_and_saved_links_before_deleting_list():
    lists_collection = FakeCollection()
    saved_lists_collection = FakeCollection()
    list_posts_collection = FakeCollection()
    repository = ListsRepository(
        lists_collection=lists_collection,
        saved_lists_collection=saved_lists_collection,
        list_posts_collection=list_posts_collection,
    )

    deleted = await repository.delete_list_and_relations("public-list")

    assert deleted == 1
    assert list_posts_collection.calls == [
        ("delete_many", {"listId": "public-list"})
    ]
    assert saved_lists_collection.calls == [
        ("delete_many", {"listId": "public-list"})
    ]
    assert lists_collection.calls == [
        ("delete_one", {"_id": "public-list"})
    ]


async def test_find_max_position_preserves_fractional_positions():
    list_posts_collection = FakeCollection(
        max_position_document={"position": 42.5}
    )
    repository = ListsRepository(
        lists_collection=object(),
        saved_lists_collection=object(),
        list_posts_collection=list_posts_collection,
    )

    max_position = await repository.find_max_position("list-1")

    assert max_position == 42.5


async def test_list_preview_update_persists_preview_and_news_count_together():
    lists_collection = FakeCollection()
    repository = ListsRepository(
        lists_collection=lists_collection,
        saved_lists_collection=object(),
        list_posts_collection=object(),
    )
    preview = {"_id": "post-1", "text": "A story"}

    await repository.update_list_preview("list-1", preview, news_count=3)

    assert lists_collection.calls == [
        (
            "update_one",
            {"_id": "list-1"},
            {"$set": {"preview": preview, "newsCount": 3}},
            False,
        )
    ]


async def test_iter_all_lists_yields_stored_documents():
    documents = [{"_id": "list-1"}, {"_id": "list-2"}]
    lists_collection = FakeCollection(documents)
    repository = ListsRepository(
        lists_collection=lists_collection,
        saved_lists_collection=object(),
        list_posts_collection=object(),
    )

    result = [document async for document in repository.iter_all_lists()]

    assert result == documents
    assert lists_collection.calls == [("find", {}, None)]


from app.services.list_service import ListService


class FakeListsRepository:
    def __init__(self, list_doc=None, list_feed_doc=None, deleted=0):
        self.list_doc = list_doc
        self.list_feed_doc = list_feed_doc
        self.deleted = deleted
        self.calls = []

    async def insert_list(self, document):
        self.calls.append(("insert_list", document))
        return {"_id": "list-1", **document}

    async def find_lists_by_owner(self, user_id):
        self.calls.append(("find_lists_by_owner", user_id))
        return []

    async def find_saved_list_ids_for_user(self, user_id):
        self.calls.append(("find_saved_list_ids_for_user", user_id))
        return []

    async def find_public_lists_by_ids(self, list_ids):
        self.calls.append(("find_public_lists_by_ids", list_ids))
        return []

    async def find_list_by_id(self, list_id):
        self.calls.append(("find_list_by_id", list_id))
        return self.list_doc

    async def find_list_feed_by_id(self, list_feed_id):
        self.calls.append(("find_list_feed_by_id", list_feed_id))
        return self.list_feed_doc

    async def find_list_feed_by_list_and_feed(self, list_id, feed_id):
        self.calls.append(("find_list_feed_by_list_and_feed", (list_id, feed_id)))
        return self.list_feed_doc

    async def find_list_feed_documents_for_list(self, list_id):
        self.calls.append(("find_list_feed_documents_for_list", list_id))
        return []

    async def update_list_preview(self, list_id, preview):
        self.calls.append(("update_list_preview", (list_id, preview)))

    async def update_list_feed_position(self, list_feed_id, position):
        self.calls.append(("update_list_feed_position", (list_feed_id, position)))
        return {"_id": "list-feed-1", "listId": "list-1", "feedId": "feed-1", "position": position}

    async def delete_list_feed(self, list_feed_id):
        self.calls.append(("delete_list_feed", list_feed_id))
        return self.deleted

    async def insert_user_list(self, document):
        self.calls.append(("insert_user_list", document))

    async def user_list_exists(self, list_id, user_id):
        self.calls.append(("user_list_exists", (list_id, user_id)))
        return False

    async def find_max_position(self, list_id):
        self.calls.append(("find_max_position", list_id))
        return 0

    async def insert_list_feed(self, document):
        self.calls.append(("insert_list_feed", document))
        return {"_id": "list-feed-1", **document}


class FakeFeedRepository:
    def __init__(self, feed_doc=None):
        self.feed_doc = feed_doc or {
            "_id": "feed-1",
            "publishedAt": "2026-07-11T00:00:00+00:00",
            "stats": {"likes": 1, "comments": 0, "reposts": 0, "views": 0},
        }
        self.calls = []

    async def find_feeds_by_ids(self, feed_ids):
        self.calls.append(("find_feeds_by_ids", feed_ids))
        return {feed_id: self.feed_doc for feed_id in feed_ids}


async def test_create_list_persists_document_with_normalized_metadata():
    lists_repository = FakeListsRepository()
    service = ListService(lists_repository=lists_repository, feed_repository=FakeFeedRepository())

    response = await service.create_list(
        current_user={"_id": "user-1"},
        payload=type(
            "Payload",
            (),
            {
                "title": "Reading list",
                "description": "Saved stories",
                "visibility": "private",
                "defaultSort": "manual",
            },
        )(),
    )

    assert response["title"] == "Reading list"
    assert response["createdByUserId"] == "user-1"
    assert lists_repository.calls[0][0] == "insert_list"


async def test_add_feed_to_list_uses_next_position_and_refreshes_preview():
    lists_repository = FakeListsRepository(
        list_doc={
            "_id": "list-1",
            "createdByUserId": "user-1",
            "visibility": "private",
            "defaultSort": "manual",
        }
    )
    feed_repository = FakeFeedRepository()
    service = ListService(lists_repository=lists_repository, feed_repository=feed_repository)

    response = await service.add_feed_to_list(
        current_user={"_id": "user-1"},
        list_id="list-1",
        feed_id="feed-1",
    )

    assert response["feedId"] == "feed-1"
    assert any(call[0] == "insert_list_feed" for call in lists_repository.calls)
    assert lists_repository.calls[-1][0] == "update_list_preview"

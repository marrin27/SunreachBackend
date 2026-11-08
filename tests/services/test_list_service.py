import pytest
from fastapi import HTTPException

from app.services.list_service import ListService


class FakeListsRepository:
    def __init__(self, list_doc=None, list_post_doc=None, deleted=0):
        self.list_doc = list_doc
        self.list_post_doc = list_post_doc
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

    async def find_list_post_by_id(self, list_post_id):
        self.calls.append(("find_list_post_by_id", list_post_id))
        return self.list_post_doc

    async def find_list_post_by_list_and_post(self, list_id, post_id):
        self.calls.append(("find_list_post_by_list_and_post", (list_id, post_id)))
        return self.list_post_doc

    async def find_list_post_documents_for_list(self, list_id):
        self.calls.append(("find_list_post_documents_for_list", list_id))
        return []

    async def update_list_preview(self, list_id, preview):
        self.calls.append(("update_list_preview", (list_id, preview)))

    async def update_list_post_position(self, list_post_id, position):
        self.calls.append(("update_list_post_position", (list_post_id, position)))
        return {"_id": "list-post-1", "listId": "list-1", "postId": "post-1", "position": position}

    async def delete_list_post(self, list_post_id):
        self.calls.append(("delete_list_post", list_post_id))
        return self.deleted

    async def insert_saved_list(self, document):
        self.calls.append(("insert_saved_list", document))
        return True

    async def delete_saved_list(self, list_id, user_id):
        self.calls.append(("delete_saved_list", (list_id, user_id)))
        return self.deleted

    async def delete_list_and_relations(self, list_id):
        self.calls.append(("delete_list_and_relations", list_id))
        return self.deleted or 1

    async def find_max_position(self, list_id):
        self.calls.append(("find_max_position", list_id))
        return 0

    async def insert_list_post(self, document):
        self.calls.append(("insert_list_post", document))
        return {"_id": "list-post-1", **document}


class FakePostRepository:
    def __init__(self, post_doc=None):
        self.post_doc = post_doc or {
            "_id": "post-1",
            "publishedAt": "2026-07-11T00:00:00+00:00",
            "stats": {"likes": 1, "comments": 0, "reposts": 0, "views": 0},
        }
        self.calls = []

    async def find_posts_by_ids(self, post_ids):
        self.calls.append(("find_posts_by_ids", post_ids))
        return {post_id: self.post_doc for post_id in post_ids}


async def test_create_list_persists_document_with_normalized_metadata():
    lists_repository = FakeListsRepository()
    service = ListService(lists_repository=lists_repository, post_repository=FakePostRepository())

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


async def test_add_post_to_list_uses_next_position_and_refreshes_preview():
    lists_repository = FakeListsRepository(
        list_doc={
            "_id": "list-1",
            "createdByUserId": "user-1",
            "visibility": "private",
            "defaultSort": "manual",
        }
    )
    post_repository = FakePostRepository()
    service = ListService(lists_repository=lists_repository, post_repository=post_repository)

    response = await service.add_post_to_list(
        current_user={"_id": "user-1"},
        list_id="list-1",
        post_id="post-1",
    )

    assert response["postId"] == "post-1"
    assert any(call[0] == "insert_list_post" for call in lists_repository.calls)
    assert lists_repository.calls[-1][0] == "update_list_preview"


async def test_save_public_list_persists_saved_list_schema():
    lists_repository = FakeListsRepository(
        list_doc={
            "_id": "public-list",
            "createdByUserId": "another-user",
            "visibility": "public",
        }
    )
    service = ListService(lists_repository=lists_repository, post_repository=FakePostRepository())

    created = await service.save_public_list(
        current_user={"_id": "user-1"},
        list_id="public-list",
    )

    assert created is True
    operation, document = next(
        call for call in lists_repository.calls if call[0] == "insert_saved_list"
    )
    assert operation == "insert_saved_list"
    assert set(document) == {"_id", "listId", "savedAt", "userId"}
    assert document["_id"]
    assert document["listId"] == "public-list"
    assert document["savedAt"].endswith("+00:00")
    assert document["userId"] == "user-1"


async def test_remove_owned_list_deletes_list_and_related_records():
    lists_repository = FakeListsRepository(
        list_doc={
            "_id": "list-1",
            "createdByUserId": "user-1",
            "visibility": "public",
        }
    )
    service = ListService(lists_repository=lists_repository, post_repository=FakePostRepository())

    await service.remove_list(current_user={"_id": "user-1"}, list_id="list-1")

    assert lists_repository.calls[-1] == ("delete_list_and_relations", "list-1")
    assert not any(call[0] == "delete_saved_list" for call in lists_repository.calls)


async def test_remove_other_users_list_only_removes_current_users_saved_link():
    lists_repository = FakeListsRepository(
        list_doc={
            "_id": "list-1",
            "createdByUserId": "another-user",
            "visibility": "public",
        },
        deleted=1,
    )
    service = ListService(lists_repository=lists_repository, post_repository=FakePostRepository())

    await service.remove_list(current_user={"_id": "user-1"}, list_id="list-1")

    assert lists_repository.calls[-1] == ("delete_saved_list", ("list-1", "user-1"))
    assert not any(
        call[0] == "delete_list_and_relations" for call in lists_repository.calls
    )


async def test_remove_unsaved_other_users_list_returns_not_found():
    lists_repository = FakeListsRepository(
        list_doc={
            "_id": "list-1",
            "createdByUserId": "another-user",
            "visibility": "public",
        }
    )
    service = ListService(lists_repository=lists_repository, post_repository=FakePostRepository())

    with pytest.raises(HTTPException) as exc_info:
        await service.remove_list(current_user={"_id": "user-1"}, list_id="list-1")

    assert exc_info.value.status_code == 404
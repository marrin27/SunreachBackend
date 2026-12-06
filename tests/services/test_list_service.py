from datetime import datetime

import pytest
from fastapi import HTTPException

from app.models.list import ListCreateRequest
from app.services.list_service import ListService


class FakeListsRepository:
    def __init__(
        self,
        list_doc=None,
        list_post_doc=None,
        list_post_documents=None,
        all_lists=None,
        owned_lists=None,
        saved_lists=None,
        deleted=0,
    ):
        self.list_doc = list_doc
        self.list_post_doc = list_post_doc
        self.list_post_documents = list_post_documents or []
        self.all_lists = all_lists or []
        self.owned_lists = owned_lists or []
        self.saved_lists = saved_lists or []
        self.deleted = deleted
        self.calls = []

    async def insert_list(self, document):
        self.calls.append(("insert_list", document))
        return {"_id": "list-1", **document}

    async def find_lists_by_owner(self, user_id):
        self.calls.append(("find_lists_by_owner", user_id))
        return [
            document
            for document in self.owned_lists
            if document.get("createdByUserId") == user_id
        ]

    async def find_saved_list_ids_for_user(self, user_id):
        self.calls.append(("find_saved_list_ids_for_user", user_id))
        return [document["_id"] for document in self.saved_lists]

    async def find_public_lists_by_ids(self, list_ids):
        self.calls.append(("find_public_lists_by_ids", list_ids))
        return [
            document for document in self.saved_lists if document["_id"] in list_ids
        ]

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
        return [
            document
            for document in self.list_post_documents
            if document.get("listId") == list_id
        ]

    async def update_list_preview(self, list_id, preview, news_count):
        self.calls.append(("update_list_preview", (list_id, preview, news_count)))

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
        inserted = {"_id": "list-post-1", **document}
        self.list_post_documents.append(inserted)
        return inserted

    async def iter_all_lists(self):
        for list_document in self.all_lists:
            yield list_document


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


class FakeUsersRepository:
    def __init__(self, users=None):
        self.users = users or []
        self.calls = []

    async def find_by_ids(self, user_ids):
        self.calls.append(("find_by_ids", user_ids))
        users_by_id = {str(document["_id"]): document for document in self.users}
        return [
            users_by_id[user_id] for user_id in user_ids if user_id in users_by_id
        ]


async def test_create_list_persists_schema_fields_and_iso_timestamps():
    lists_repository = FakeListsRepository()
    service = ListService(lists_repository=lists_repository, post_repository=FakePostRepository())

    response = await service.create_list(
        current_user={"_id": "user-1"},
        payload=ListCreateRequest(
            name="Reading list",
            description="Saved stories",
            visibility="private",
            defaultSort="manual",
        ),
    )

    assert response["name"] == "Reading list"
    assert response["description"] == "Saved stories"
    assert response["createdByUserId"] == "user-1"
    persisted = lists_repository.calls[0][1]
    assert isinstance(persisted["_id"], str)
    assert persisted["createdByUserId"] == "user-1"
    assert persisted["visibility"] == "private"
    assert persisted["preview"] is None
    assert persisted["newsCount"] == 0
    assert datetime.fromisoformat(persisted["createdAt"]).utcoffset() is not None
    assert datetime.fromisoformat(persisted["updatedAt"]).utcoffset() is not None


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
    inserted = next(
        call[1] for call in lists_repository.calls if call[0] == "insert_list_post"
    )
    assert isinstance(inserted["_id"], str)
    assert inserted["addedByUserId"] == "user-1"
    assert datetime.fromisoformat(inserted["addedAt"]).utcoffset() is not None
    assert isinstance(inserted["position"], float)
    _, (_, preview, news_count) = lists_repository.calls[-1]
    assert preview == post_repository.post_doc
    assert news_count == 1


def test_iso_timestamps_with_different_offsets_sort_chronologically():
    service = ListService(
        lists_repository=FakeListsRepository(),
        post_repository=FakePostRepository(),
    )
    # Compare parsed offsets rather than lexical timestamps, whose text order differs here.
    items = [
        {
            "listPost": {"_id": "older", "addedAt": "2026-01-01T00:00:00Z"},
            "post": {"_id": "post-1"},
        },
        {
            "listPost": {
                "_id": "newer",
                "addedAt": "2026-02-01T01:00:00+01:00",
            },
            "post": {"_id": "post-2"},
        },
    ]

    ordered = service._sort_list_post_items(items, "addedRecent")

    assert [item["listPost"]["_id"] for item in ordered] == ["newer", "older"]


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
    assert datetime.fromisoformat(document["savedAt"]).utcoffset() is not None
    assert document["userId"] == "user-1"


async def test_backfill_refreshes_preview_and_news_count_for_every_list():
    posts = {
        "post-1": {
            "_id": "post-1",
            "stats": {"likes": 2, "comments": 1, "reposts": 3, "views": 4},
        },
        "post-2": {
            "_id": "post-2",
            "stats": {"likes": 1, "comments": 0, "reposts": 0, "views": 0},
        },
    }

    class MultiPostRepository:
        async def find_posts_by_ids(self, post_ids):
            return {post_id: posts[post_id] for post_id in post_ids if post_id in posts}

    lists_repository = FakeListsRepository(
        all_lists=[
            {"_id": "list-1", "defaultSort": "popular"},
            {"_id": "list-2", "defaultSort": "manual"},
        ],
        list_post_documents=[
            {"_id": "relation-1", "listId": "list-1", "postId": "post-1", "position": 1},
            {"_id": "relation-2", "listId": "list-1", "postId": "post-2", "position": 2},
            {"_id": "relation-3", "listId": "list-2", "postId": "post-2", "position": 1},
        ],
    )
    service = ListService(
        lists_repository=lists_repository,
        post_repository=MultiPostRepository(),
    )

    refreshed = await service.refresh_all_list_previews()

    assert refreshed == 2
    assert [
        call for call in lists_repository.calls if call[0] == "update_list_preview"
    ] == [
        ("update_list_preview", ("list-1", posts["post-1"], 2)),
        ("update_list_preview", ("list-2", posts["post-2"], 1)),
    ]


def test_popular_sort_sums_likes_comments_reposts_and_views():
    service = ListService(
        lists_repository=FakeListsRepository(),
        post_repository=FakePostRepository(),
    )
    items = [
        {
            "listPost": {"_id": "many-likes", "position": 1},
            "post": {"_id": "post-1", "stats": {"likes": 10}},
        },
        {
            "listPost": {"_id": "combined", "position": 2},
            "post": {
                "_id": "post-2",
                "stats": {"likes": 3, "comments": 3, "reposts": 3, "views": 3},
            },
        },
    ]

    ordered = service._sort_list_post_items(items, "popular")

    assert [item["listPost"]["_id"] for item in ordered] == ["combined", "many-likes"]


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


async def test_list_my_and_saved_lists_inlines_creators_with_one_batched_lookup():
    lists_repository = FakeListsRepository(
        owned_lists=[
            {
                "_id": "list-1",
                "createdByUserId": "user-1",
                "visibility": "private",
                "defaultSort": "manual",
            }
        ],
        saved_lists=[
            {
                "_id": "list-2",
                "createdByUserId": "user-2",
                "visibility": "public",
                "defaultSort": "manual",
            }
        ],
    )
    users_repository = FakeUsersRepository(
        [
            {
                "_id": "user-1",
                "displayName": "Reader One",
                "handle": "reader",
                "initials": "RO",
            },
            {
                "_id": "user-2",
                "displayName": "Reporter Two",
                "handle": "reporter",
                "initials": "RT",
            },
        ]
    )
    service = ListService(
        lists_repository=lists_repository,
        post_repository=FakePostRepository(),
        users_repository=users_repository,
    )

    response = await service.list_my_and_saved_lists(current_user={"_id": "user-1"})

    assert users_repository.calls == [("find_by_ids", ["user-1", "user-2"])]
    creators_by_list = {item["_id"]: item["createdBy"] for item in response["items"]}
    assert creators_by_list["list-1"].id == "user-1"
    assert creators_by_list["list-1"].handle == "reader"
    assert creators_by_list["list-2"].id == "user-2"
    assert creators_by_list["list-2"].handle == "reporter"


async def test_create_list_inlines_creator_without_persisting_it():
    lists_repository = FakeListsRepository()
    service = ListService(
        lists_repository=lists_repository,
        post_repository=FakePostRepository(),
    )

    response = await service.create_list(
        current_user={
            "_id": "user-1",
            "displayName": "Reader One",
            "handle": "reader",
            "initials": "RO",
        },
        payload=ListCreateRequest(name="Reading list"),
    )

    assert response["createdBy"].id == "user-1"
    assert response["createdBy"].handle == "reader"
    persisted = lists_repository.calls[0][1]
    assert "createdBy" not in persisted


async def test_list_my_and_saved_lists_leaves_created_by_null_for_missing_creator():
    lists_repository = FakeListsRepository(
        saved_lists=[
            {
                "_id": "list-1",
                "createdByUserId": "deleted-user",
                "visibility": "public",
                "defaultSort": "manual",
            }
        ]
    )
    service = ListService(
        lists_repository=lists_repository,
        post_repository=FakePostRepository(),
        users_repository=FakeUsersRepository([]),
    )

    response = await service.list_my_and_saved_lists(current_user={"_id": "user-1"})

    assert response["items"][0]["createdBy"] is None
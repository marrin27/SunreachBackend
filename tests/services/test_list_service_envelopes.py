from app.services.list_service import ListService


class FakeListsRepository:
    def __init__(self, own_lists=None, list_posts=None):
        self.own_lists = own_lists or []
        self.list_posts = list_posts or []

    async def find_lists_by_owner(self, user_id):
        return list(self.own_lists)

    async def find_saved_list_ids_for_user(self, user_id):
        return []

    async def find_public_lists_by_ids(self, list_ids):
        return []

    async def find_list_post_documents_for_list(self, list_id):
        return [item for item in self.list_posts if item["listId"] == list_id]

    async def update_list_preview(self, list_id,preview, news_count):
        self.preview_updates = getattr(self,"preview_updates", [])
        self.preview_updates.append((list_id, preview, news_count))
        
class FakePostRepository:
    def __init__(self, posts=None, users=None, forums=None):
        self.posts = posts or {}
        self.users = users or {}
        self.forums = forums or {}
        self.user_calls = []
        self.forum_calls = []

    async def find_posts_by_ids(self, post_ids):
        return {pid: self.posts[pid] for pid in post_ids if pid in self.posts}

    async def find_users_by_ids(self, user_ids):
        self.user_calls.append(set(user_ids))
        return {uid: self.users[uid] for uid in user_ids if uid in self.users}

    async def find_forums_by_ids(self, forum_ids):
        self.forum_calls.append(set(forum_ids))
        return {fid: self.forums[fid] for fid in forum_ids if fid in self.forums}


class FakeUsersRepository:
    async def find_by_ids(self, user_ids):
        return [
            {"_id": uid, "handle": "owner", "displayName": "Owner", "initials": "OW"}
            for uid in user_ids
        ]


def _post(post_id, *, author_id="user-1", forum_id=None):
    document = {
        "_id": post_id,
        "publicId": f"pub-{post_id}",
        "type": "news",
        "authorId": author_id,
        "publishedAt": "2026-01-01T00:00:00+00:00",
        "status": "published",
        "title": f"Title {post_id}",
        "pages": [],
    }
    if forum_id:
        document["container"] = {"type": "forum", "id": forum_id}
    return document


USERS = {
    "user-1": {
        "_id": "user-1",
        "handle": "@ana",
        "displayName": "Ana",
        "initials": "AN",
    }
}
FORUMS = {"forum-1": {"_id": "forum-1", "title": "Urban", "routeSlug": "urban"}}


def _service(post_repository, lists_repository):
    return ListService(
        lists_repository=lists_repository,
        post_repository=post_repository,
        users_repository=FakeUsersRepository(),
    )


async def test_list_overview_preview_is_a_post_envelope():
    post_repository = FakePostRepository(users=USERS, forums=FORUMS)
    lists_repository = FakeListsRepository(
        own_lists=[
            {
                "_id": "list-1",
                "createdByUserId": "user-1",
                "preview": _post("post-1", forum_id="forum-1"),
            },
            {"_id": "list-2", "createdByUserId": "user-1", "preview": None},
        ]
    )

    result = await _service(post_repository, lists_repository).list_my_and_saved_lists(
        {"_id": "user-1"}
    )
    previews = {item["_id"]: item["preview"] for item in result["items"]}

    assert previews["list-2"] is None
    envelope = previews["list-1"]
    assert envelope["entityType"] == "news"
    assert envelope["entityId"] == "post-1"
    assert envelope["author"]["handle"] == "ana"
    assert envelope["forum"]["routeSlug"] == "urban"
    assert envelope["entity"]["title"] == "Title post-1"
    assert len(post_repository.user_calls) == 1
    assert len(post_repository.forum_calls) == 1


async def test_list_posts_are_post_envelopes_with_batched_lookups():
    post_repository = FakePostRepository(
        posts={"post-1": _post("post-1"), "post-2": _post("post-2", forum_id="forum-1")},
        users=USERS,
        forums=FORUMS,
    )
    lists_repository = FakeListsRepository(
        list_posts=[
            {"_id": "lp-1", "listId": "list-1", "postId": "post-1", "position": 1000.0},
            {"_id": "lp-2", "listId": "list-1", "postId": "post-2", "position": 2000.0},
        ]
    )
    service = _service(post_repository, lists_repository)
    service._get_list_or_404 = _fake_list
    service._assert_read_permission = lambda *args, **kwargs: None

    result = await service.list_list_posts(
        {"_id": "user-1"}, "list-1", "manual", limit=10, skip=0
    )

    assert result["count"] == 2
    first, second = result["items"]
    assert first["postId"] == "post-1"
    assert first["post"]["entityId"] == "post-1"
    assert first["post"]["author"]["displayName"] == "Ana"
    assert first["post"]["forum"] is None
    assert second["post"]["forum"]["title"] == "Urban"
    assert len(post_repository.user_calls) == 1


async def _fake_list(list_id):
    return {"_id": list_id, "defaultSort": "manual", "visibility": "public"}


async def test_list_overview_backfills_preview_for_lists_without_one():
    """Seeded lists have no `preview` key; the overview must still get one."""
    post_repository = FakePostRepository(
        posts={"post-1": _post("post-1")},
        users=USERS,
        forums=FORUMS,
    )
    lists_repository = FakeListsRepository(
        own_lists=[
            {"_id": "list-1", "createdByUserId": "user-1"},
            {"_id": "list-2", "createdByUserId": "user-1", "preview": None},
        ],
        list_posts=[
            {"_id": "lp-1", "listId": "list-1", "postId": "post-1", "position": 0},
        ],
    )
    
    result = await _service(post_repository, lists_repository).list_my_and_saved_lists(
        {"_id": "user-1"}
    )
    items = {item["_id"]: item for item in result["items"]}
    
    assert items["list-1"]["preview"]["entityId"] == "post-1"
    assert items["list-1"]["newsCount"] == 1
    # An explicitly empty list (`preview: None`) is not recomputed.
    assert items["list-2"]["preview"] is None
    assert [update[0] for update in lists_repository.preview_updates] == ["list-1"]
    
    

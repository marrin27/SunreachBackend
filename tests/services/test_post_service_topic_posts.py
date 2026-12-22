from app.services.post_service import PostService


def news(post_id, text, author_id="author-1", container_type="user"):
    return {
        "_id": post_id,
        "publicId": f"pub-{post_id}",
        "type": "news",
        "authorId": author_id,
        "container": {"type": container_type, "id": "owner-1"},
        "text": text,
        "visibility": {"scope": "global"},
        "status": "published",
        "publishedAt": "2026-01-01T00:00:00.000Z",
        "newsData": {"tone": "Health", "pages": []},
        "opinionData": None,
    }


class FakePostRepository:
    def __init__(self, documents, inactive_author_ids=()):
        self.documents = documents
        self.inactive_author_ids = set(inactive_author_ids)
        self.queries = []

    async def find_posts(self, *, query, limit):
        self.queries.append(query)
        documents = [
            document
            for document in self.documents
            if self._matches(document, query)
        ]
        return documents[:limit]

    @staticmethod
    def _matches(document, query):
        """Mirror the Mongo query operators exercised by these topic tests."""
        if "_id" in query and document["_id"] not in query["_id"]["$in"]:
            return False
        if "text" in query:
            import re

            if not re.search(query["text"]["$regex"], document["text"], re.I):
                return False
        if query.get("container.type") == {"$ne": "forum"}:
            return document["container"]["type"] != "forum"
        return True

    async def find_active_user_ids(self, user_ids):
        return {user_id for user_id in user_ids if user_id not in self.inactive_author_ids}

    def id_variants(self, value):
        return [value]

    async def find_users_by_ids(self, user_ids):
        return {}

    async def find_forums_by_ids(self, forum_ids):
        return {}


def build_service(repository):
    return PostService(
        post_repository=repository,
        post_comments_repository=None,
        subscriptions_repository=None,
        post_interactions_repository=None,
    )


async def list_topic(service, **overrides):
    params = {
        "topic": "Flu season",
        "seed": "trend-1",
        "pinned_post_ids": [],
        "current_user": {"_id": "viewer"},
        "limit": 3,
    }
    params.update(overrides)
    return await service.list_topic_posts(**params)


async def test_topic_posts_put_keyword_matches_before_filler():
    repository = FakePostRepository(
        [
            news("a", "Unrelated city budget vote"),
            news("b", "Flu shots available this weekend"),
            news("c", "Another unrelated story"),
        ]
    )

    response = await list_topic(build_service(repository), limit=2)

    page_one_ids = [item.entityId for item in response.items]
    assert page_one_ids[0] == "b"
    assert len(page_one_ids) == 2
    assert response.hasMore is True
    assert response.nextCursor == "2"

    second_page = await list_topic(build_service(repository), limit=2, cursor="2")
    second_ids = [item.entityId for item in second_page.items]
    assert second_ids == [item for item in ("a", "b", "c") if item not in page_one_ids]
    assert second_page.hasMore is False
    assert set(page_one_ids) | set(second_ids) == {"a", "b", "c"}
    assert not (set(page_one_ids) & set(second_ids))


async def test_topic_posts_are_never_empty_when_no_keyword_matches():
    repository = FakePostRepository(
        [news("a", "City budget"), news("b", "Road works"), news("c", "Local sports")]
    )

    response = await list_topic(build_service(repository), topic="Quantum", limit=3)

    assert {item.entityId for item in response.items} == {"a", "b", "c"}


async def test_topic_posts_are_stable_per_seed_and_differ_between_seeds():
    repository = FakePostRepository(
        [news(str(index), f"Story {index}") for index in range(10)]
    )
    service = build_service(repository)

    first = await list_topic(service, topic="zzzz", seed="trend-a", limit=3)
    again = await list_topic(service, topic="zzzz", seed="trend-a", limit=3)
    other = await list_topic(service, topic="zzzz", seed="trend-b", limit=3)

    assert [item.entityId for item in first.items] == [item.entityId for item in again.items]
    assert [item.entityId for item in first.items] != [item.entityId for item in other.items]


async def test_topic_posts_start_with_pinned_posts_and_skip_forum_and_inactive_authors():
    repository = FakePostRepository(
        [
            news("pinned", "Pinned story"),
            news("forum", "Flu in a forum", container_type="forum"),
            news("ghost", "Flu from inactive", author_id="ghost"),
            news("ok", "Flu update"),
        ],
        inactive_author_ids={"ghost"},
    )

    response = await list_topic(build_service(repository), pinned_post_ids=["pinned"], limit=5)
    ids = [item.entityId for item in response.items]

    assert ids[0] == "pinned"
    assert "forum" not in ids
    assert "ghost" not in ids
    assert "ok" in ids


def test_topic_keywords_keep_distinct_words_of_four_or_more_letters():
    assert PostService._topic_keywords("The flu shots & AI") == ["shots"]
    assert PostService._topic_keywords("Flu season flu SEASON") == ["season"]
    assert PostService._topic_keywords("a bc def") == []


def test_global_home_query_excludes_forum_containers():
    service = build_service(FakePostRepository([]))

    query = service._build_home_post_query(
        current_user_id="me",
        followed_user_ids=[],
        joined_forum_ids=[],
        selected_types=["news"],
        source="global",
        cursor_payload=None,
    )

    assert query["$or"][0]["container.type"] == {"$ne": "forum"}
    assert service._matches_home_visibility(
        document=news("f", "x", container_type="forum"),
        current_user_id="me",
        followed_user_ids=[],
        joined_forum_ids=[],
        source="global",
    ) is False

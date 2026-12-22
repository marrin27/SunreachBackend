import pytest
from fastapi import HTTPException

from app.services.post_service import PostService


class FakePostRepository:
    def __init__(
        self,
        *,
        user=None,
        user_by_handle=None,
        forum=None,
        forum_by_slug=None,
    ):
        self.user = user
        self.user_by_handle = user_by_handle
        self.forum = forum
        self.forum_by_slug = forum_by_slug
        self.user_id_lookups = []
        self.user_handle_lookups = []
        self.forum_id_lookups = []
        self.forum_slug_lookups = []
        self.find_posts_calls = []

    async def find_user_by_id(self, user_id):
        self.user_id_lookups.append(user_id)
        return self.user

    async def find_user_by_handle(self, handle):
        self.user_handle_lookups.append(handle)
        return self.user_by_handle

    async def find_forum_by_id(self, forum_id):
        self.forum_id_lookups.append(forum_id)
        return self.forum

    async def find_forum_by_forum_id(self, forum_id):
        self.forum_slug_lookups.append(forum_id)
        return self.forum_by_slug

    async def find_posts(self, *, query, limit):
        self.find_posts_calls.append({"query": query, "limit": limit})
        return []

    @staticmethod
    def id_variants(value):
        return [value]


def build_service(post_repository):
    return PostService(
        post_repository=post_repository,
        post_comments_repository=None,
        subscriptions_repository=None,
        post_interactions_repository=None,
    )


async def test_list_user_posts_resolves_user_by_id():
    post_repository = FakePostRepository(user={"_id": "user-1"})
    service = build_service(post_repository)

    response = await service.list_user_posts(
        user_id="user-1",
        current_user=None,
        types=["news"],
        limit=20,
        cursor=None,
    )

    assert response.items == []
    assert post_repository.user_id_lookups == ["user-1"]
    assert post_repository.user_handle_lookups == []
    assert post_repository.find_posts_calls[0]["query"]["container.id"] == {
        "$in": ["user-1"]
    }


async def test_list_user_posts_falls_back_to_handle_when_id_not_found():
    post_repository = FakePostRepository(user_by_handle={"_id": "user-2"})
    service = build_service(post_repository)

    response = await service.list_user_posts(
        user_id="Reporter",
        current_user=None,
        types=["news"],
        limit=20,
        cursor=None,
    )

    assert response.items == []
    assert post_repository.user_id_lookups == ["Reporter"]
    assert post_repository.user_handle_lookups == ["reporter"]
    assert post_repository.find_posts_calls[0]["query"]["container.id"] == {
        "$in": ["user-2"]
    }


async def test_list_user_posts_raises_404_when_user_not_found():
    post_repository = FakePostRepository()
    service = build_service(post_repository)

    with pytest.raises(HTTPException) as exc_info:
        await service.list_user_posts(
            user_id="missing-user",
            current_user=None,
            types=["news"],
            limit=20,
            cursor=None,
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "User not found."
    assert post_repository.user_id_lookups == ["missing-user"]
    assert post_repository.user_handle_lookups == ["missing-user"]
    assert post_repository.find_posts_calls == []


async def test_list_forum_posts_resolves_forum_by_id():
    post_repository = FakePostRepository(
        forum={"_id": "forum-1", "routeSlug": "daily"}
    )
    service = build_service(post_repository)

    response = await service.list_forum_posts(
        forum_id="forum-1",
        current_user=None,
        types=["news"],
        limit=20,
        cursor=None,
    )

    assert response.items == []
    assert post_repository.forum_id_lookups == ["forum-1"]
    assert post_repository.forum_slug_lookups == []
    assert post_repository.find_posts_calls[0]["query"]["container.id"] == {
        "$in": ["forum-1"]
    }


async def test_list_forum_posts_falls_back_to_route_slug_when_id_not_found():
    post_repository = FakePostRepository(
        forum_by_slug={"_id": "forum-2", "routeSlug": "daily"}
    )
    service = build_service(post_repository)

    response = await service.list_forum_posts(
        forum_id="daily",
        current_user=None,
        types=["news"],
        limit=20,
        cursor=None,
    )

    assert response.items == []
    assert post_repository.forum_id_lookups == ["daily"]
    assert post_repository.forum_slug_lookups == ["daily"]
    assert post_repository.find_posts_calls[0]["query"]["container.id"] == {
        "$in": ["forum-2"]
    }


async def test_list_forum_posts_raises_404_when_forum_not_found():
    post_repository = FakePostRepository()
    service = build_service(post_repository)

    with pytest.raises(HTTPException) as exc_info:
        await service.list_forum_posts(
            forum_id="missing-forum",
            current_user=None,
            types=["news"],
            limit=20,
            cursor=None,
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Forum not found."
    assert post_repository.forum_id_lookups == ["missing-forum"]
    assert post_repository.forum_slug_lookups == ["missing-forum"]
    assert post_repository.find_posts_calls == []

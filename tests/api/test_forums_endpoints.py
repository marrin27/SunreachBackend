from app.dependencies.auth import get_current_user_document, get_optional_current_user_document
from app.dependencies.services import get_post_repository, get_post_service, get_subscriptions_repository

CURRENT_USER = {"_id": "user-1"}
OPTIONAL_USER = {"_id": "viewer-1"}


class FakeSubscriptionsRepository:
    async def find_joined_forum_ids(self, user_id: str):
        assert user_id == "user-1"
        return ["forum-2", "forum-missing", "forum-1"]


class FakePostRepository:
    async def find_forums_by_ids(self, forum_ids):
        assert forum_ids == {"forum-1", "forum-2", "forum-missing"}
        return {
            "forum-1": {"_id": "forum-1", "title": "First Forum", "routeSlug": "first"},
            "forum-2": {"_id": "forum-2", "title": "Second Forum", "routeSlug": "second"},
        }


class FakePostService:
    def __init__(self):
        self.calls = []

    async def list_forum_posts(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "items": [],
            "nextCursor": None,
            "hasMore": False,
            "limit": kwargs["limit"],
            "source": "forums",
            "types": kwargs["types"] or ["news"],
        }


def test_list_joined_forums_preserves_membership_order_and_filters_missing(client):
    client.app.dependency_overrides[get_current_user_document] = lambda: CURRENT_USER
    client.app.dependency_overrides[get_subscriptions_repository] = FakeSubscriptionsRepository
    client.app.dependency_overrides[get_post_repository] = FakePostRepository

    response = client.get("/api/v1/forums")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "_id": "forum-2",
                "title": "Second Forum",
                "routeSlug": "second",
                "bannerUrl": None,
                "bannerAlt": None,
                "description": "",
                "memberCount": None,
                "isMember": True,
            },
            {
                "_id": "forum-1",
                "title": "First Forum",
                "routeSlug": "first",
                "bannerUrl": None,
                "bannerAlt": None,
                "description": "",
                "memberCount": None,
                "isMember": True,
            },
        ],
        "count": 2,
    }


def test_list_forum_posts_passes_route_and_query_parameters(client):
    post_service = FakePostService()
    client.app.dependency_overrides[get_optional_current_user_document] = lambda: OPTIONAL_USER
    client.app.dependency_overrides[get_post_service] = lambda: post_service

    response = client.get("/api/v1/forums/daily/posts?types=opinion&limit=4&cursor=next")

    assert response.status_code == 200
    assert post_service.calls[0] == {
        "forum_id": "daily",
        "current_user": OPTIONAL_USER,
        "types": ["opinion"],
        "limit": 4,
        "cursor": "next",
    }
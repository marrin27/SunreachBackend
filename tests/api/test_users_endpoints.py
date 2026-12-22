from app.dependencies.auth import get_current_user_document, get_optional_current_user_document
from app.dependencies.services import get_post_service, get_user_service

CURRENT_USER = {"_id": "user-1"}
OPTIONAL_USER = {"_id": "viewer-1"}
PUBLISHED_AT = "2026-07-11T12:00:00+00:00"
PUBLIC_USER = {
    "_id": "user-2",
    "displayName": "Reporter Two",
    "handle": "@reporter",
    "initials": "RT",
}


class FakeUserService:
    def __init__(self):
        self.calls = []

    async def list_followed_users(self, **kwargs):
        self.calls.append(("list_followed_users", kwargs))
        return {"items": [PUBLIC_USER], "count": 1}

    async def get_user(self, **kwargs):
        self.calls.append(("get_user", kwargs))
        return {
            "user": PUBLIC_USER,
            "recentNews": [],
            "hasMoreNews": False,
            "recentNewsLimit": 10,
        }


class FakePostService:
    def __init__(self):
        self.calls = []

    async def list_user_posts(self, **kwargs):
        self.calls.append(kwargs)
        return {
            "items": [],
            "nextCursor": None,
            "hasMore": False,
            "limit": kwargs["limit"],
            "source": "users",
            "types": kwargs["types"] or ["news"],
        }


def test_list_users_endpoint_delegates_to_user_service(client):
    service = FakeUserService()
    client.app.dependency_overrides[get_current_user_document] = lambda: CURRENT_USER
    client.app.dependency_overrides[get_user_service] = lambda: service

    response = client.get("/api/v1/users")

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert service.calls[0] == ("list_followed_users", {"current_user": CURRENT_USER})


def test_get_user_endpoint_passes_user_id(client):
    service = FakeUserService()
    client.app.dependency_overrides[get_current_user_document] = lambda: CURRENT_USER
    client.app.dependency_overrides[get_user_service] = lambda: service

    response = client.get("/api/v1/users/user-2")

    assert response.status_code == 200
    assert response.json()["user"]["_id"] == "user-2"
    assert service.calls[0] == ("get_user", {"identifier": "user-2"})


def test_list_user_posts_endpoint_passes_identifier_and_query(client):
    service = FakePostService()
    client.app.dependency_overrides[get_optional_current_user_document] = lambda: OPTIONAL_USER
    client.app.dependency_overrides[get_post_service] = lambda: service

    response = client.get("/api/v1/users/reporter/posts?types=news&limit=6&cursor=next")

    assert response.status_code == 200
    assert service.calls[0] == {
        "user_id": "reporter",
        "current_user": OPTIONAL_USER,
        "types": ["news"],
        "limit": 6,
        "cursor": "next",
    }
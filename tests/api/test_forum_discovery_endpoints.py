import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.forums import router as forums_router
from app.api.v1.search import router as search_router
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_forum_service
from app.models.post import ForumListResponse, ForumResponse


def forum_payload(forum_id="forum-1", is_member=False):
    return ForumResponse.model_validate(
        {
            "_id": forum_id,
            "title": "Urban alerts",
            "routeSlug": "urban-alerts",
            "bannerUrl": None,
            "bannerAlt": None,
            "description": "Traffic and incidents.",
            "memberCount": 12,
            "isMember": is_member,
        }
    )


class FakeForumService:
    def __init__(self):
        self.calls = []

    async def get_forum(self, *, identifier, current_user):
        self.calls.append(("get_forum", identifier))
        return forum_payload(is_member=True)

    async def discover_forums(self, *, current_user, limit):
        self.calls.append(("discover_forums", limit))
        return ForumListResponse(items=[forum_payload("forum-2")], count=1)

    async def search_forums(self, *, current_user, query, limit):
        self.calls.append(("search_forums", query, limit))
        return ForumListResponse(items=[forum_payload("forum-3")], count=1)


@pytest.fixture
def service_and_client():
    app = FastAPI()
    app.include_router(forums_router, prefix="/api/v1")
    app.include_router(search_router, prefix="/api/v1")
    service = FakeForumService()
    app.dependency_overrides[get_current_user_document] = lambda: {"_id": "user-1"}
    app.dependency_overrides[get_forum_service] = lambda: service

    return service, TestClient(app)


def test_get_forum_endpoint_returns_the_public_forum_with_membership(service_and_client):
    service, client = service_and_client

    response = client.get("/api/v1/forums/urban-alerts")

    assert response.status_code == 200
    body = response.json()
    assert body["_id"] == "forum-1"
    assert body["isMember"] is True
    assert body["description"] == "Traffic and incidents."
    assert service.calls == [("get_forum", "urban-alerts")]


def test_discover_route_is_not_treated_as_a_forum_identifier(service_and_client):
    service, client = service_and_client

    response = client.get("/api/v1/forums/discover?limit=5")

    assert response.status_code == 200
    assert response.json()["items"][0]["_id"] == "forum-2"
    assert service.calls == [("discover_forums", 5)]


def test_search_forums_endpoint_requires_a_query(service_and_client):
    _, client = service_and_client

    assert client.get("/api/v1/search/forums").status_code == 422


def test_search_forums_endpoint_delegates_query_and_limit(service_and_client):
    service, client = service_and_client

    response = client.get("/api/v1/search/forums?q=urban&limit=3")

    assert response.status_code == 200
    assert response.json()["items"][0]["_id"] == "forum-3"
    assert service.calls == [("search_forums", "urban", 3)]

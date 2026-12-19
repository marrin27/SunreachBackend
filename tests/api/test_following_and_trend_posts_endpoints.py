from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.explore import router as explore_router
from app.api.v1.users import router as users_router
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_explore_service, get_user_service
from app.mappers.user_mapper import build_followed_user_summary
from app.models.post import PostResponse
from app.models.user import FollowedUserSummary, FollowedUserSummaryList


class FakeUserService:
    async def list_followed_user_summaries(self, *, current_user):
        return FollowedUserSummaryList(
            items=[
                FollowedUserSummary(
                    id="u1", handle="agencyone", displayName="Agency One", avatarUrl=None
                )
            ],
            count=1,
        )


class FakeExploreService:
    def __init__(self):
        self.calls = []

    async def list_trend_posts(self, *, trend_id, current_user, limit, cursor=None):
        self.calls.append((trend_id, limit, cursor))
        return PostResponse(
            items=[], nextCursor=None, hasMore=False, limit=limit, source="global", types=["news"]
        )


def build_client(**overrides):
    app = FastAPI()
    app.include_router(users_router)
    app.include_router(explore_router)
    app.dependency_overrides[get_current_user_document] = lambda: {"_id": "me"}
    for dependency, value in overrides.items():
        app.dependency_overrides[dependency] = value
    return TestClient(app)


def test_following_endpoint_returns_only_essential_fields():
    client = build_client(**{})
    client.app.dependency_overrides[get_user_service] = lambda: FakeUserService()

    response = client.get("/users/following")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {"id": "u1", "handle": "agencyone", "displayName": "Agency One", "avatarUrl": None}
        ],
        "count": 1,
    }


def test_trend_posts_endpoint_forwards_trend_id_and_limit():
    service = FakeExploreService()
    client = build_client()
    client.app.dependency_overrides[get_explore_service] = lambda: service

    response = client.get("/explore/trends/trend-1/posts?limit=5")

    assert response.status_code == 200
    assert service.calls == [("trend-1", 5, None)]


def test_trend_posts_endpoint_forwards_cursor():
    service = FakeExploreService()
    client = build_client()
    client.app.dependency_overrides[get_explore_service] = lambda: service

    response = client.get("/explore/trends/trend-1/posts?limit=5&cursor=abc")

    assert response.status_code == 200
    assert service.calls == [("trend-1", 5, "abc")]


def test_followed_user_summary_skips_documents_without_handle():
    assert build_followed_user_summary({"_id": "u1", "displayName": "No Handle"}) is None
    summary = build_followed_user_summary(
        {"_id": "u2", "handle": "@Agency", "displayName": "Agency", "avatarUrl": "a.png"}
    )
    assert summary.handle == "Agency"
    assert summary.avatarUrl == "a.png"

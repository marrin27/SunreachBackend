import pytest
from fastapi import HTTPException

from app.services.forum_service import ForumService


class FakePostRepository:
    def __init__(self, forums=None):
        self.forums = forums or []
        self.calls = []

    async def find_forum_by_id(self, forum_id):
        self.calls.append(("find_forum_by_id", forum_id))
        return next((forum for forum in self.forums if forum["_id"] == forum_id), None)

    async def find_forum_by_forum_id(self, forum_id):
        self.calls.append(("find_forum_by_forum_id", forum_id))
        return next(
            (forum for forum in self.forums if forum.get("routeSlug") == forum_id),
            None,
        )

    async def find_discover_forums(self, *, exclude_forum_ids, limit):
        self.calls.append(("find_discover_forums", exclude_forum_ids, limit))
        return [
            forum for forum in self.forums if forum["_id"] not in exclude_forum_ids
        ][:limit]

    async def search_forums(self, *, query, limit):
        self.calls.append(("search_forums", query, limit))
        return [
            forum for forum in self.forums if query.lower() in forum["title"].lower()
        ][:limit]


class FakeSubscriptionsRepository:
    def __init__(self, joined_ids=None):
        self.joined_ids = joined_ids or []

    async def find_joined_forum_ids(self, user_id):
        return list(self.joined_ids)

    async def is_forum_member(self, *, user_id, forum_id):
        return forum_id in self.joined_ids


FORUMS = [
    {
        "_id": "forum-1",
        "title": "Urban alerts",
        "routeSlug": "urban-alerts",
        "description": "Traffic and incidents.",
        "memberCount": 12,
    },
    {"_id": "forum-2", "title": "Everyday economy", "routeSlug": "economy"},
]
CURRENT_USER = {"_id": "user-1"}


def build_service(joined_ids=None):
    return ForumService(
        post_repository=FakePostRepository(FORUMS),
        subscriptions_repository=FakeSubscriptionsRepository(joined_ids),
    )


async def test_get_forum_resolves_backend_id_and_reports_membership():
    service = build_service(joined_ids=["forum-1"])

    forum = await service.get_forum(identifier="forum-1", current_user=CURRENT_USER)

    assert forum.id == "forum-1"
    assert forum.isMember is True
    assert forum.description == "Traffic and incidents."
    assert forum.memberCount == 12


async def test_get_forum_falls_back_to_route_slug_for_non_members():
    service = build_service(joined_ids=["forum-1"])

    forum = await service.get_forum(identifier="economy", current_user=CURRENT_USER)

    assert forum.id == "forum-2"
    assert forum.routeSlug == "economy"
    assert forum.isMember is False
    assert forum.description == ""
    assert forum.memberCount is None


async def test_get_forum_raises_not_found_for_unknown_identifier():
    service = build_service()

    with pytest.raises(HTTPException) as exc_info:
        await service.get_forum(identifier="missing", current_user=CURRENT_USER)

    assert exc_info.value.status_code == 404


async def test_discover_forums_excludes_joined_forums():
    service = build_service(joined_ids=["forum-1"])

    page = await service.discover_forums(current_user=CURRENT_USER, limit=10)

    assert [forum.id for forum in page.items] == ["forum-2"]
    assert page.count == 1
    assert page.items[0].isMember is False


async def test_search_forums_marks_membership_on_every_result():
    service = build_service(joined_ids=["forum-1"])

    page = await service.search_forums(
        current_user=CURRENT_USER, query="e", limit=10
    )

    assert {forum.id: forum.isMember for forum in page.items} == {
        "forum-1": True,
        "forum-2": False,
    }

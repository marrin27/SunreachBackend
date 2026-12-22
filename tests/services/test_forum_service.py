import pytest
from fastapi import HTTPException

from app.services.forum_service import ForumService


class FakePostRepository:
    def __init__(self, forums=None, users=None):
        self.forums = forums or []
        self.users = users or {}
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

    async def find_users_by_ids(self, user_ids):
        self.calls.append(("find_users_by_ids", user_ids))
        return {
            user_id: self.users[user_id]
            for user_id in user_ids
            if user_id in self.users
        }


class FakeSubscriptionsRepository:
    def __init__(self, joined_ids=None, memberships=None):
        self.joined_ids = joined_ids or []
        self.memberships = memberships or []

    async def find_joined_forum_ids(self, user_id):
        return list(self.joined_ids)

    async def is_forum_member(self, *, user_id, forum_id):
        return forum_id in self.joined_ids

    async def find_forum_memberships(self, forum_ids):
        target_ids = set(forum_ids)
        return [
            membership
            for membership in self.memberships
            if str(membership.get("forumId")) in target_ids
        ]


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


def build_service(joined_ids=None, *, forums=None, memberships=None, users=None):
    return ForumService(
        post_repository=FakePostRepository(FORUMS if forums is None else forums, users=users),
        subscriptions_repository=FakeSubscriptionsRepository(
            joined_ids, memberships=memberships
        ),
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


async def test_get_forum_orders_members_by_role_and_resolves_viewer_role():
    forums = [
        {
            "_id": "forum-1",
            "title": "Urban alerts",
            "routeSlug": "urban-alerts",
            "createdByUserId": "user-admin",
        }
    ]
    users = {
        "user-admin": {"_id": "user-admin", "handle": "admin", "displayName": "Admin"},
        "user-1": {"_id": "user-1", "handle": "reader", "displayName": "Reader"},
        "user-mod": {"_id": "user-mod", "handle": "mod", "displayName": "Moderator"},
    }
    memberships = [
        {"forumId": "forum-1", "userId": "user-1", "role": "member", "memberSince": "2026-01-03T00:00:00Z"},
        {"forumId": "forum-1", "userId": "user-mod", "role": "moderator", "memberSince": "2026-01-02T00:00:00Z"},
        {"forumId": "forum-1", "userId": "user-admin", "role": "admin", "memberSince": "2026-01-01T00:00:00Z"},
    ]
    service = build_service(
        joined_ids=["forum-1"], forums=forums, memberships=memberships, users=users
    )

    forum = await service.get_forum(identifier="forum-1", current_user=CURRENT_USER)

    assert forum.myRole == "member"
    assert forum.createdBy is not None
    assert forum.createdBy.id == "user-admin"
    assert [(member.id, member.role) for member in forum.members] == [
        ("user-admin", "admin"),
        ("user-mod", "moderator"),
        ("user-1", "member"),
    ]

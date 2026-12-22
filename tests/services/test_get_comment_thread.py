"""Tests for PostService.get_comment_thread (comment deep links)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from fastapi import HTTPException

from app.services.post_service import (
    FOCUSED_REPLIES_LIMIT,
    REPLIES_PREVIEW_LIMIT,
    PostService,
)

BASE = datetime(2026, 1, 1, tzinfo=UTC)


def make_comment(comment_id: str, *, parent: str | None, minutes: int) -> dict:
    created = BASE + timedelta(minutes=minutes)
    return {
        "_id": comment_id,
        "postId": "post-1",
        "authorId": "user-1",
        "parentComment": parent,
        "text": f"text {comment_id}",
        "createdAt": created,
        "updatedAt": created,
    }


class FakeCommentsRepository:
    def __init__(self, comments: list[dict]) -> None:
        self.comments = {comment["_id"]: comment for comment in comments}

    async def find_comment_by_id(self, *, post_id: str, comment_id: str):
        return self.comments.get(comment_id)

    async def find_replies(self, *, post_id: str, parent_comment: str, limit: int, cursor_payload=None):
        # Mirrors the real repository: replies to replies belong to the thread.
        direct = {c["_id"] for c in self.comments.values() if c["parentComment"] == parent_comment}
        replies = [
            c for c in self.comments.values() if c["parentComment"] == parent_comment or c["parentComment"] in direct
        ]
        replies.sort(key=lambda c: (c["createdAt"], c["_id"]), reverse=True)
        return replies[:limit]

    async def count_replies(self, *, post_id: str, parent_comment: str) -> int:
        direct = {c["_id"] for c in self.comments.values() if c["parentComment"] == parent_comment}
        return sum(
            1
            for c in self.comments.values()
            if c["parentComment"] == parent_comment or c["parentComment"] in direct
        )


class FakePostRepository:
    async def find_users_by_ids(self, ids):
        return {}


def build_service(reply_count: int) -> PostService:
    comments = [make_comment("parent", parent=None, minutes=0)]
    comments += [make_comment(f"r{i:03d}", parent="parent", minutes=i + 1) for i in range(reply_count)]
    service = PostService.__new__(PostService)
    service.post_repository = FakePostRepository()
    service.post_comments_repository = FakeCommentsRepository(comments)

    async def resolve(**_kwargs):
        return {"_id": "post-1"}

    service._resolve_public_post_document = resolve
    return service


def get_thread(service: PostService, comment_id: str, reply_id: str | None = None):
    return asyncio.run(
        service.get_comment_thread(
            scope="u",
            handle_id="someone",
            post_type="news",
            post_id="abc",
            comment_id=comment_id,
            reply_id=reply_id,
            current_user=None,
        )
    )


def test_returns_regular_preview_without_focus() -> None:
    thread = get_thread(build_service(10), "parent")

    assert len(thread.replies) == REPLIES_PREVIEW_LIMIT
    assert thread.hasMoreReplies is True
    assert thread.repliesNextCursor is not None


def test_includes_every_reply_up_to_the_focused_one() -> None:
    # Replies are newest first: r009 is position 0 and r004 is position 5.
    thread = get_thread(build_service(10), "parent", reply_id="r004")

    assert [reply.id for reply in thread.replies][-1] == "r004"
    assert len(thread.replies) == 6
    assert thread.hasMoreReplies is True


def test_resolves_a_reply_id_passed_as_the_comment() -> None:
    thread = get_thread(build_service(10), "r004")

    assert thread.id == "parent"
    assert thread.replies[-1].id == "r004"


def test_focus_inside_the_preview_keeps_the_regular_preview() -> None:
    thread = get_thread(build_service(10), "parent", reply_id="r009")

    assert len(thread.replies) == REPLIES_PREVIEW_LIMIT


def test_focus_beyond_the_limit_falls_back_to_the_preview() -> None:
    service = build_service(FOCUSED_REPLIES_LIMIT + 20)

    thread = get_thread(service, "parent", reply_id="r000")

    assert len(thread.replies) == REPLIES_PREVIEW_LIMIT
    assert thread.hasMoreReplies is True


def test_no_more_replies_when_the_thread_is_short() -> None:
    thread = get_thread(build_service(2), "parent", reply_id="r000")

    assert len(thread.replies) == 2
    assert thread.hasMoreReplies is False
    assert thread.repliesNextCursor is None


def test_unknown_comment_answers_404() -> None:
    with pytest.raises(HTTPException) as error:
        get_thread(build_service(1), "missing")

    assert error.value.status_code == 404


def test_resolves_a_reply_to_a_reply_to_the_thread_root() -> None:
    service = build_service(3)
    service.post_comments_repository.comments["deep"] = make_comment("deep", parent="r001", minutes=50)

    thread = get_thread(service, "deep")

    assert thread.id == "parent"
    assert "deep" in [reply.id for reply in thread.replies]

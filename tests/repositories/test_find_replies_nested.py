"""Tests for PostCommentsRepository.find_replies with nested replies."""

from __future__ import annotations

import asyncio

from app.repositories.post_comments_repository import PostCommentsRepository


class FakeCursor:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    def sort(self, _spec):
        self.documents = sorted(self.documents, key=lambda d: (d["createdAt"], d["_id"]), reverse=True)
        return self

    def limit(self, count: int):
        self.documents = self.documents[:count]
        return self

    def __aiter__(self):
        async def iterate():
            for document in self.documents:
                yield document

        return iterate()


class FakeCollection:
    def __init__(self, documents: list[dict]) -> None:
        self.documents = documents

    def find(self, query: dict) -> FakeCursor:
        parent = query["parentComment"]
        allowed = parent["$in"] if isinstance(parent, dict) else [parent]
        return FakeCursor(
            [d for d in self.documents if d["postId"] == query["postId"] and d["parentComment"] in allowed]
        )


def comment(comment_id: str, parent: str | None, created: int) -> dict:
    return {"_id": comment_id, "postId": "p", "parentComment": parent, "createdAt": created}


def test_includes_replies_to_replies_and_excludes_other_threads() -> None:
    repository = PostCommentsRepository(
        FakeCollection(
            [
                comment("root", None, 0),
                comment("r1", "root", 1),
                comment("r2", "root", 2),
                comment("deep", "r1", 3),
                comment("other-root", None, 0),
                comment("other-reply", "other-root", 4),
            ]
        )
    )

    replies = asyncio.run(repository.find_replies(post_id="p", parent_comment="root", limit=10))

    assert [item["_id"] for item in replies] == ["deep", "r2", "r1"]

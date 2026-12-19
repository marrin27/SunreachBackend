"""Top-level comments must come with a preview of their replies."""

from datetime import UTC, datetime

from app.services.post_service import REPLIES_PREVIEW_LIMIT, PostService


def _comment(comment_id, parent=None, minute=0):
    moment = datetime(2024, 10, 1, 10, minute, tzinfo=UTC)

    return {
        "_id": comment_id,
        "postId": "post-1",
        "authorId": "user-1",
        "parentComment": parent,
        "text": f"text {comment_id}",
        "likes": 0,
        "dislikes": 0,
        "createdAt": moment,
        "updatedAt": moment,
    }


class FakeCommentsRepository:
    def __init__(self, replies_by_parent):
        self.replies_by_parent = replies_by_parent
        self.calls = []

    async def find_replies(self, *, post_id, parent_comment, limit, cursor_payload=None):
        self.calls.append((parent_comment, limit))
        return self.replies_by_parent.get(parent_comment, [])[:limit]

    async def count_replies(self, *, post_id: str, parent_comment: str) -> int:
        return len(self.replies_by_parent.get(parent_comment, []))


class FakePostRepository:
    async def find_users_by_ids(self, user_ids):
        return {
            user_id: {"_id": user_id, "handle": "ana", "displayName": "Ana"}
            for user_id in user_ids
        }


def _service(replies_by_parent):
    comments_repository = FakeCommentsRepository(replies_by_parent)
    service = PostService(
        post_repository=FakePostRepository(),
        post_comments_repository=comments_repository,
        subscriptions_repository=None,
        post_interactions_repository=None,
    )

    return service, comments_repository


async def test_parent_comments_include_their_first_replies():
    service, repository = _service(
        {"c1": [_comment("r1", "c1", 1), _comment("r2", "c1", 2)]}
    )

    result = await service._build_parent_comment_responses(
        post_id="post-1",
        parent_comments=[_comment("c1"), _comment("c2", minute=5)],
    )

    assert [reply.id for reply in result[0].replies] == ["r1", "r2"]
    assert result[0].hasMoreReplies is False
    assert result[0].repliesNextCursor is None
    assert result[1].replies == []
    assert {call[0] for call in repository.calls} == {"c1", "c2"}


async def test_reply_preview_is_capped_and_exposes_a_cursor():
    replies = [_comment(f"r{index}", "c1", index) for index in range(REPLIES_PREVIEW_LIMIT + 2)]
    service, _ = _service({"c1": replies})

    result = await service._build_parent_comment_responses(
        post_id="post-1",
        parent_comments=[_comment("c1")],
    )

    assert len(result[0].replies) == REPLIES_PREVIEW_LIMIT
    assert result[0].hasMoreReplies is True
    assert result[0].repliesNextCursor
    assert result[0].repliesLimit == REPLIES_PREVIEW_LIMIT
    assert result[0].replies[0].author.handle == "ana"

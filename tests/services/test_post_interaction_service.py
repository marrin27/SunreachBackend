from app.services.post_interaction_service import PostInteractionService


class FakePostRepository:
    def __init__(self, document=None):
        self.document = document
        self.vote_calls = []
        self.repost_calls = []
        self.find_calls = []

    async def find_user_by_handle(self, handle):
        return {"_id": "user-2", "handle": handle}

    async def find_forum_by_forum_id(self, forum_id):
        return {"_id": "forum-1", "routeSlug": forum_id}

    async def find_by_public_route(self, **kwargs):
        self.find_calls.append(kwargs)
        return self.document

    async def apply_vote_delta(self, **kwargs):
        self.vote_calls.append(kwargs)

    async def increment_reposts(self, **kwargs):
        self.repost_calls.append(kwargs)

    def owner_type_from_scope(self, scope):
        return "user" if scope == "u" else "forum"


class FakeSubscriptionsRepository:
    def __init__(self, can_interact=True):
        self.can_interact = can_interact
        self.calls = []

    async def is_following(self, **kwargs):
        self.calls.append(kwargs)
        return self.can_interact

    async def is_forum_member(self, **kwargs):
        self.calls.append(kwargs)
        return self.can_interact


class FakePostInteractionsRepository:
    def __init__(self, interaction=None, previous_value=None, became_active=False):
        self.interaction = interaction
        self.previous_value = previous_value
        self.became_active = became_active
        self.calls = []

    async def upsert_vote(self, **kwargs):
        self.calls.append(("upsert_vote", kwargs))
        return self.interaction, self.previous_value

    async def delete_vote(self, **kwargs):
        self.calls.append(("delete_vote", kwargs))
        return self.previous_value

    async def upsert_repost(self, **kwargs):
        self.calls.append(("upsert_repost", kwargs))
        return self.interaction, self.became_active


async def test_vote_updates_counters_when_value_changes():
    # A downvote-to-upvote transition verifies the counter receives both the old and new values.
    post_repository = FakePostRepository(
        document={
            "_id": "post-1",
            "type": "news",
            "visibility": {"scope": "global"},
            "authorId": "user-2",
        }
    )
    subscriptions_repository = FakeSubscriptionsRepository(can_interact=True)
    interactions_repository = FakePostInteractionsRepository(
        interaction={
            "postId": "post-1",
            "userId": "user-1",
            "value": 1,
            "createdAt": "2026-07-11T12:00:00+00:00",
            "updatedAt": "2026-07-11T12:00:00+00:00",
        },
        previous_value=-1,
    )
    service = PostInteractionService(
        post_repository=post_repository,
        subscriptions_repository=subscriptions_repository,
        post_interactions_repository=interactions_repository,
    )

    response = await service.vote(
        current_user={"_id": "user-1"},
        scope="u",
        handle_id="reader",
        post_type="news",
        post_id="public-1",
        value=1,
    )

    assert response.kind == "vote"
    assert response.value == 1
    assert post_repository.vote_calls[0]["previous_value"] == -1
    assert post_repository.vote_calls[0]["new_value"] == 1


async def test_repost_increments_counter_only_when_new_repost_is_created():
    # became_active distinguishes a new repost from a repeat operation with no counter change.
    post_repository = FakePostRepository(
        document={
            "_id": "post-1",
            "type": "news",
            "visibility": {"scope": "global"},
            "authorId": "user-2",
        }
    )
    subscriptions_repository = FakeSubscriptionsRepository(can_interact=True)
    interactions_repository = FakePostInteractionsRepository(
        interaction={
            "postId": "post-1",
            "userId": "user-1",
            "value": 1,
            "createdAt": "2026-07-11T12:00:00+00:00",
            "updatedAt": "2026-07-11T12:00:00+00:00",
        },
        became_active=True,
    )
    service = PostInteractionService(
        post_repository=post_repository,
        subscriptions_repository=subscriptions_repository,
        post_interactions_repository=interactions_repository,
    )

    response = await service.repost(
        current_user={"_id": "user-1"},
        scope="u",
        handle_id="reader",
        post_type="news",
        post_id="public-1",
    )

    assert response.kind == "repost"
    assert post_repository.repost_calls[0]["post_id"] == "post-1"
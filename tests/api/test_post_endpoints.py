from app.dependencies.auth import get_current_user_document, get_optional_current_user_document
from app.dependencies.services import get_post_interaction_service, get_post_service

CURRENT_USER = {"_id": "user-1"}
OPTIONAL_USER = {"_id": "viewer-1"}
PUBLISHED_AT = "2026-07-11T12:00:00+00:00"


def post_item(entity_type="news"):
    return {
        "entityType": entity_type,
        "entityId": "post-1",
        "publicId": "public-1",
        "publishedAt": PUBLISHED_AT,
        "entity": {"_id": "post-1", "publicId": "public-1"},
    }


def post_response(source="global", types=None):
    return {
        "items": [post_item()],
        "nextCursor": None,
        "hasMore": False,
        "limit": 20,
        "source": source,
        "types": types or ["news"],
    }


def post_detail_response(entity_type="news"):
    return {
        "item": post_item(entity_type),
        "parentComments": [],
        "parentCommentsLimit": 10,
        "parentCommentsNextCursor": None,
        "hasMoreParentComments": False,
    }


def comments_response(parent_comment=None, limit=10):
    return {
        "items": [],
        "nextCursor": None,
        "hasMore": False,
        "limit": limit,
        "parentComment": parent_comment,
    }


def interaction_response(kind="vote", value=1):
    return {
        "postId": "post-1",
        "userId": "user-1",
        "entityType": "news",
        "kind": kind,
        "value": value,
        "createdAt": PUBLISHED_AT,
        "updatedAt": PUBLISHED_AT,
    }


class FakePostService:
    def __init__(self):
        self.calls = []

    async def get_post(self, **kwargs):
        self.calls.append(("get_post", kwargs))
        return post_response(source=kwargs["source"], types=kwargs["types"] or ["news"])

    async def create_post(self, **kwargs):
        self.calls.append(("create_post", kwargs))
        return post_detail_response(kwargs["payload"].type)

    async def get_public_detail(self, **kwargs):
        self.calls.append(("get_public_detail", kwargs))
        return post_detail_response(kwargs["post_type"])

    async def list_parent_comments(self, **kwargs):
        self.calls.append(("list_parent_comments", kwargs))
        return comments_response(limit=kwargs["limit"])

    async def list_comment_replies(self, **kwargs):
        self.calls.append(("list_comment_replies", kwargs))
        return comments_response(parent_comment=kwargs["comment_id"], limit=kwargs["limit"])


class FakePostInteractionService:
    def __init__(self):
        self.calls = []

    async def vote(self, **kwargs):
        self.calls.append(("vote", kwargs))
        return interaction_response(value=kwargs["value"])

    async def delete_vote(self, **kwargs):
        self.calls.append(("delete_vote", kwargs))

    async def repost(self, **kwargs):
        self.calls.append(("repost", kwargs))
        return interaction_response(kind="repost", value=1)


def install_post_overrides(client, post_service=None, interaction_service=None):
    post_service = post_service or FakePostService()
    interaction_service = interaction_service or FakePostInteractionService()
    client.app.dependency_overrides[get_current_user_document] = lambda: CURRENT_USER
    client.app.dependency_overrides[get_optional_current_user_document] = lambda: OPTIONAL_USER
    client.app.dependency_overrides[get_post_service] = lambda: post_service
    client.app.dependency_overrides[get_post_interaction_service] = lambda: interaction_service
    return post_service, interaction_service


def test_get_post_endpoint_passes_query_parameters(client):
    post_service, _ = install_post_overrides(client)

    response = client.get(
        "/api/v1/posts?source=forums&types=news&types=opinion&limit=5&cursor=abc"
    )

    assert response.status_code == 200
    call_name, kwargs = post_service.calls[0]
    assert call_name == "get_post"
    assert kwargs["current_user"] == CURRENT_USER
    assert kwargs["source"] == "forums"
    assert kwargs["types"] == ["news", "opinion"]
    assert kwargs["limit"] == 5
    assert kwargs["cursor"] == "abc"


def test_create_post_endpoint_passes_request_body(client):
    post_service, _ = install_post_overrides(client)

    response = client.post(
        "/api/v1/posts",
        json={
            "type": "news",
            "text": "A published update",
            "container": {"type": "user", "id": "user-1"},
            "visibility": {"scope": "global"},
        },
    )

    assert response.status_code == 201
    _, kwargs = post_service.calls[0]
    assert kwargs["current_user"] == CURRENT_USER
    assert kwargs["payload"].type == "news"
    assert kwargs["payload"].container.type == "user"


def test_get_post_detail_endpoint_passes_route_parameters(client):
    post_service, _ = install_post_overrides(client)

    response = client.get("/api/v1/posts/u/reader/news/public-1")

    assert response.status_code == 200
    _, kwargs = post_service.calls[0]
    assert kwargs == {
        "scope": "u",
        "handle_id": "reader",
        "post_type": "news",
        "post_id": "public-1",
        "current_user": OPTIONAL_USER,
    }


def test_list_parent_comments_endpoint_passes_pagination(client):
    post_service, _ = install_post_overrides(client)

    response = client.get("/api/v1/posts/u/reader/news/public-1/comments?limit=3&cursor=c1")

    assert response.status_code == 200
    _, kwargs = post_service.calls[0]
    assert kwargs["limit"] == 3
    assert kwargs["cursor"] == "c1"
    assert kwargs["post_id"] == "public-1"


def test_list_comment_replies_endpoint_passes_comment_id(client):
    post_service, _ = install_post_overrides(client)

    response = client.get("/api/v1/posts/u/reader/news/public-1/comments/comment-1/replies?limit=2")

    assert response.status_code == 200
    _, kwargs = post_service.calls[0]
    assert kwargs["comment_id"] == "comment-1"
    assert kwargs["limit"] == 2


def test_vote_endpoint_passes_vote_value(client):
    _, interaction_service = install_post_overrides(client)

    response = client.post(
        "/api/v1/posts/u/reader/news/public-1/vote",
        json={"value": -1},
    )

    assert response.status_code == 200
    _, kwargs = interaction_service.calls[0]
    assert kwargs["current_user"] == CURRENT_USER
    assert kwargs["value"] == -1


def test_vote_endpoint_rejects_invalid_vote_value(client):
    install_post_overrides(client)

    response = client.post(
        "/api/v1/posts/u/reader/news/public-1/vote",
        json={"value": 0},
    )

    assert response.status_code == 422


def test_delete_vote_endpoint_returns_no_content(client):
    _, interaction_service = install_post_overrides(client)

    response = client.delete("/api/v1/posts/u/reader/news/public-1/vote")

    assert response.status_code == 204
    assert response.content == b""
    assert interaction_service.calls[0][0] == "delete_vote"


def test_repost_endpoint_delegates_to_interaction_service(client):
    _, interaction_service = install_post_overrides(client)

    response = client.post("/api/v1/posts/u/reader/news/public-1/repost")

    assert response.status_code == 200
    assert response.json()["kind"] == "repost"
    assert interaction_service.calls[0][0] == "repost"
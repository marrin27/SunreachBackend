from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_list_service

CURRENT_USER = {"_id": "user-1"}
NOW = "2026-07-11T12:00:00+00:00"


def list_response(list_id="list-1"):
    return {
        "_id": list_id,
        "name": "Reading list",
        "description": "Saved stories",
        "visibility": "private",
        "defaultSort": "manual",
        "preview": None,
        "newsCount": 0,
        "createdByUserId": "user-1",
        "createdBy": {
            "id": "user-1",
            "handle": "reader",
            "displayName": "Reader One",
            "initials": "RO",
            "avatarUrl": None,
            "bio": "",
        },
        "createdAt": NOW,
        "updatedAt": NOW,
    }


def list_post_response(position=1000):
    return {
        "_id": "list-post-1",
        "listId": "list-1",
        "postId": "post-1",
        "addedAt": NOW,
        "position": position,
        "post": {"_id": "post-1", "publicId": "public-1"},
    }


class FakeListService:
    def __init__(self, save_created=True):
        self.calls = []
        self.save_created = save_created

    async def create_list(self, **kwargs):
        self.calls.append(("create_list", kwargs))
        return list_response()

    async def list_my_and_saved_lists(self, **kwargs):
        self.calls.append(("list_my_and_saved_lists", kwargs))
        return {"items": [list_response()], "count": 1}

    async def save_public_list(self, **kwargs):
        self.calls.append(("save_public_list", kwargs))
        return self.save_created

    async def remove_list(self, **kwargs):
        self.calls.append(("remove_list", kwargs))

    async def list_list_posts(self, **kwargs):
        self.calls.append(("list_list_posts", kwargs))
        return {"items": [list_post_response()], "count": 1, "limit": kwargs["limit"], "skip": kwargs["skip"]}

    async def add_post_to_list(self, **kwargs):
        self.calls.append(("add_post_to_list", kwargs))
        return list_post_response()

    async def update_list_post_position(self, **kwargs):
        self.calls.append(("update_list_post_position", kwargs))
        return list_post_response(position=kwargs["payload"].position)

    async def delete_list_post(self, **kwargs):
        self.calls.append(("delete_list_post", kwargs))


def install_list_overrides(client, service=None):
    service = service or FakeListService()
    client.app.dependency_overrides[get_current_user_document] = lambda: CURRENT_USER
    client.app.dependency_overrides[get_list_service] = lambda: service
    return service


def test_create_list_endpoint_accepts_name_field(client):
    service = install_list_overrides(client)

    response = client.post(
        "/api/v1/lists",
        json={"name": "Reading list", "description": "Saved stories", "visibility": "private"},
    )

    assert response.status_code == 201
    assert response.json()["_id"] == "list-1"
    _, kwargs = service.calls[0]
    assert kwargs["current_user"] == CURRENT_USER
    assert kwargs["payload"].name == "Reading list"


def test_create_list_endpoint_rejects_invalid_visibility(client):
    service = install_list_overrides(client)

    response = client.post(
        "/api/v1/lists",
        json={"name": "Reading list", "description": "", "visibility": "unlisted"},
    )

    assert response.status_code == 422
    assert service.calls == []


def test_get_my_lists_endpoint_delegates_to_service(client):
    service = install_list_overrides(client)

    response = client.get("/api/v1/lists")

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["items"][0]["newsCount"] == 0
    assert service.calls[0] == ("list_my_and_saved_lists", {"current_user": CURRENT_USER})


def test_get_my_lists_endpoint_serializes_inline_creator(client):
    install_list_overrides(client)

    response = client.get("/api/v1/lists")

    assert response.json()["items"][0]["createdBy"]["handle"] == "reader"


def test_save_public_list_returns_created_or_ok(client):
    created_service = install_list_overrides(client, FakeListService(save_created=True))

    created_response = client.post("/api/v1/lists/public-list")

    assert created_response.status_code == 201
    assert created_service.calls[0][1]["list_id"] == "public-list"

    client.app.dependency_overrides.clear()
    existing_service = install_list_overrides(client, FakeListService(save_created=False))

    existing_response = client.post("/api/v1/lists/public-list")

    assert existing_response.status_code == 200
    assert existing_service.calls[0][1]["list_id"] == "public-list"


def test_delete_list_endpoint_delegates_to_service(client):
    service = install_list_overrides(client)

    response = client.delete("/api/v1/lists/list-1")

    assert response.status_code == 204
    assert response.content == b""
    assert service.calls[0] == (
        "remove_list",
        {"current_user": CURRENT_USER, "list_id": "list-1"},
    )


def test_get_list_posts_endpoint_passes_pagination_and_sort(client):
    service = install_list_overrides(client)

    response = client.get("/api/v1/lists/list-1/posts?sort=recent&limit=5&skip=10")

    assert response.status_code == 200
    _, kwargs = service.calls[0]
    assert kwargs == {
        "current_user": CURRENT_USER,
        "list_id": "list-1",
        "sort": "recent",
        "limit": 5,
        "skip": 10,
    }


def test_add_post_to_list_endpoint_uses_path_parameters(client):
    service = install_list_overrides(client)

    response = client.post("/api/v1/lists/list-1/posts/post-1")

    assert response.status_code == 201
    _, kwargs = service.calls[0]
    assert kwargs["list_id"] == "list-1"
    assert kwargs["post_id"] == "post-1"


def test_update_list_post_position_endpoint_passes_position_body(client):
    service = install_list_overrides(client)

    response = client.patch(
        "/api/v1/lists/list-1/posts/post-1/position",
        json={"position": 42},
    )

    assert response.status_code == 200
    assert response.json()["position"] == 42
    _, kwargs = service.calls[0]
    assert kwargs["list_id"] == "list-1"
    assert kwargs["post_id"] == "post-1"
    assert kwargs["payload"].position == 42


def test_update_list_post_position_accepts_fractional_position(client):
    service = install_list_overrides(client)

    response = client.patch(
        "/api/v1/lists/list-1/posts/post-1/position",
        json={"position": 42.5},
    )

    assert response.status_code == 200
    assert response.json()["position"] == 42.5
    _, kwargs = service.calls[0]
    assert kwargs["payload"].position == 42.5


def test_delete_list_post_endpoint_returns_no_content(client):
    service = install_list_overrides(client)

    response = client.delete("/api/v1/lists/list-1/posts/post-1")

    assert response.status_code == 204
    assert response.content == b""
    assert service.calls[0] == (
        "delete_list_post",
        {"current_user": CURRENT_USER, "list_id": "list-1", "post_id": "post-1"},
    )
from app.dependencies.auth import get_current_user_document
from app.dependencies.services import get_media_service

CURRENT_USER = {"_id": "user-1"}
NOW = "2026-07-11T12:00:00+00:00"


def media_response(media_id="media-1"):
    return {
        "id": media_id,
        "original_filename": "photo.png",
        "content_type": "image/png",
        "size_bytes": 11,
        "sha256": "abc123",
        "url": "http://example.test/photo.png",
        "status": "ready",
        "created_at": NOW,
    }


class FakeMediaService:
    def __init__(self):
        self.calls = []

    async def upload_file(self, **kwargs):
        self.calls.append(("upload_file", kwargs))
        return media_response()

    async def get_media(self, media_id: str):
        self.calls.append(("get_media", {"media_id": media_id}))
        return media_response(media_id)

    async def delete_media(self, **kwargs):
        self.calls.append(("delete_media", kwargs))


def install_media_overrides(client, service=None):
    service = service or FakeMediaService()
    client.app.dependency_overrides[get_current_user_document] = lambda: CURRENT_USER
    client.app.dependency_overrides[get_media_service] = lambda: service
    return service


def test_upload_media_endpoint_passes_file_and_user(client):
    service = install_media_overrides(client)

    response = client.post(
        "/api/v1/media",
        files={"file": ("photo.png", b"image bytes", "image/png")},
    )

    assert response.status_code == 201
    assert response.json()["id"] == "media-1"
    _, kwargs = service.calls[0]
    assert kwargs["current_user"] == CURRENT_USER
    assert kwargs["file"].filename == "photo.png"


def test_get_media_endpoint_passes_media_id(client):
    service = install_media_overrides(client)

    response = client.get("/api/v1/media/media-1")

    assert response.status_code == 200
    assert response.json()["id"] == "media-1"
    assert service.calls[0] == ("get_media", {"media_id": "media-1"})


def test_delete_media_endpoint_returns_no_content(client):
    service = install_media_overrides(client)

    response = client.delete("/api/v1/media/media-1")

    assert response.status_code == 204
    assert response.content == b""
    assert service.calls[0] == (
        "delete_media",
        {"media_id": "media-1", "current_user": CURRENT_USER},
    )

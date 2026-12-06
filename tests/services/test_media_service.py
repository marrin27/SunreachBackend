
import pytest

from app.services.media_service import MediaService


class FakeMediaRepository:
    def __init__(self, document=None):
        self.document = document
        self.created = []
        self.deleted = []
        self.calls = []

    async def create(self, document):
        self.created.append(document)

    async def find_by_id(self, media_id):
        self.calls.append(("find_by_id", media_id))
        return self.document

    async def mark_deleted(self, media_id):
        self.deleted.append(media_id)


class FakeMediaStorage:
    def __init__(self):
        self.saved = []
        self.deleted = []

    async def save_file(self, temporary_path, object_key, content_type):
        self.saved.append((temporary_path, object_key, content_type))

    async def delete_file(self, object_key):
        self.deleted.append(object_key)

    async def get_url(self, object_key):
        return f"https://example.test/{object_key}"


class FakeUploadFile:
    def __init__(self, filename="photo.png", content_type="image/png", payload=b"hello"):
        self.filename = filename
        self.content_type = content_type
        self.payload = payload
        self.closed = False

    async def read(self, size=-1):
        if self.closed:
            return b""
        if size < 0:
            # A negative size consumes the remaining payload, matching a whole-file upload read.
            data = self.payload
            self.payload = b""
            return data
        if size <= 0:
            return b""
        chunk = self.payload[:size]
        self.payload = self.payload[size:]
        return chunk

    async def close(self):
        self.closed = True


async def test_upload_file_persists_media_and_returns_metadata():
    repository = FakeMediaRepository()
    storage = FakeMediaStorage()
    service = MediaService(media_repository=repository, media_storage=storage)

    response = await service.upload_file(
        file=FakeUploadFile(),
        current_user={"_id": "user-1"},
    )

    assert response.status == "ready"
    assert response.original_filename == "photo.png"
    assert repository.created[0]["created_by"] == "user-1"
    assert storage.saved[0][2] == "image/png"


async def test_delete_media_rejects_non_owner_and_marks_deleted_on_success():
    repository = FakeMediaRepository(
        document={
            "_id": "media-1",
            "object_key": "images/2026/07/media-1.png",
            "status": "ready",
            "created_by": "user-2",
        }
    )
    storage = FakeMediaStorage()
    service = MediaService(media_repository=repository, media_storage=storage)

    with pytest.raises(Exception) as exc_info:
        await service.delete_media(media_id="media-1", current_user={"_id": "user-1"})

    assert exc_info.value.status_code == 403

    repository.document = {
        "_id": "media-1",
        "object_key": "images/2026/07/media-1.png",
        "status": "ready",
        "created_by": "user-1",
    }
    await service.delete_media(media_id="media-1", current_user={"_id": "user-1"})

    assert repository.deleted == ["media-1"]

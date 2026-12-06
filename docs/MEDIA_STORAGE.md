# Media Storage

The media endpoints use a storage abstraction instead of exposing local file
paths from the API. The active driver is selected with `STORAGE_DRIVER`.

Local development defaults:

```env
STORAGE_DRIVER=local
PUBLIC_BASE_URL=http://localhost:8000
LOCAL_MEDIA_DIR=.dev-media
LOCAL_MEDIA_ROUTE=/simulated-media
MAX_MEDIA_SIZE_BYTES=209715200
MONGO_MEDIA_COLLECTION=media
```

MinIO/S3-compatible configuration is prepared for later:

```env
STORAGE_DRIVER=minio
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=devuser
MINIO_SECRET_KEY=devpassword
MINIO_BUCKET=media
MINIO_SECURE=false
MEDIA_URL_TTL_MINUTES=30
```

The MinIO driver uses `boto3` lazily. Install it before enabling
`STORAGE_DRIVER=minio`.

## Upload Media

```http
POST /api/v1/media
Authorization: Bearer ACCESS_JWT
Content-Type: multipart/form-data
```

Form field:

```txt
file
```

Allowed MIME types:

```txt
image/jpeg
image/jpg
image/png
image/webp
image/gif
video/mp4
video/webm
video/quicktime
audio/mpeg
audio/mp3
audio/wav
audio/ogg
```

Example response:

```json
{
  "id": "media_id",
  "original_filename": "video.mp4",
  "content_type": "video/mp4",
  "size_bytes": 1234567,
  "sha256": "hash",
  "url": "http://localhost:8000/simulated-media/videos/2026/05/media_id.mp4",
  "status": "ready",
  "created_at": "2026-05-25T10:00:00Z"
}
```

### Get Media Metadata

```http
GET /api/v1/media/{media_id}
Authorization: Bearer ACCESS_JWT
```

### Delete Media

```http
DELETE /api/v1/media/{media_id}
Authorization: Bearer ACCESS_JWT
```

Deleting media removes the object from the configured storage and marks the
metadata document as deleted.

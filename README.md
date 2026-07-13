# Sunreach Backend

Backend API powering the Sunreach social platform.

Sunreach is an open-source social news platform focused on modularity, scalability, accessibility and community-driven discussions. This repository contains the FastAPI backend responsible for authentication, business logic, media management and data persistence.

The current implemented surface is authentication and session management:

- Login with email, handle with `@`, or handle without `@`.
- Argon2 password verification.
- JWT access tokens.
- Rotating refresh tokens stored in MongoDB.
- Logout by refresh-token revocation.
- Current-user profile lookup with Bearer authentication.
  
## Features

- JWT authentication
- Refresh token rotation
- MongoDB persistence
- Media management
- Feed interactions
- OpenAPI documentation
- Modular architecture

## Tech Stack

- Python 3.13
- FastAPI
- PyMongo Async API
- MongoDB
- Pydantic v2
- Pydantic Settings
- PyJWT
- Argon2 password hashing through `pwdlib[argon2]`
- SlowAPI rate limiting

## Project Status

🚧 Sunreach Backend is currently under active development.

The API is not considered production-ready yet. Features and endpoints may change before the first stable release.

## Project Structure

```txt
app/
|-- main.py
|-- api/
|   `-- v1/
|       |-- auth.py
|       |-- health.py
|       `-- router.py
|-- core/
|   |-- config.py
|   `-- security.py
|-- database/
|   `-- mongodb.py
|-- dependencies/
|   |-- auth.py
|   |-- mongodb.py
|   `-- services.py
|-- mappers/
|   `-- user_mapper.py
|-- middlewares/
|-- models/
|   |-- auth.py
|   `-- user.py
|-- repositories/
|   |-- refresh_tokens_repository.py
|   `-- users_repository.py
|-- services/
|   |-- auth_service.py
|   |-- firebase.py
|   `-- rate_limit.py
`-- utils/
    |-- generate_password_hash.py
    `-- normalization.py
```

## Requirements

Create a virtual environment with Python 3.13 and install the dependencies from `requirements.txt`.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks script execution, run this once in the terminal:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

For Command Prompt instead of PowerShell:

```bat
py -3.13 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Environment Variables

Create a `.env` file in the backend root. Example:

```env
APP_NAME=Sunreach
APP_VERSION=0.1.0
APP_HOST=0.0.0.0
APP_PORT=8000
APP_RELOAD=true

MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=development
MONGO_USERS_COLLECTION=users
MONGO_REFRESH_TOKENS_COLLECTION=refresh_tokens

JWT_SECRET_KEY=replace_with_a_secure_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=30

CORS_ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000

ABUSE_WINDOW=60
ABUSE_THRESHOLD=100
ABUSE_BASE_BAN=300
ABUSE_BAN_FACTOR=2
RATE_LIMIT=100/minute

FIREBASE_ENABLED=false
```

Generate a local JWT secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Do not use the default or example secret outside local development.

## Run The API

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Default local URLs:

```txt
API:  http://localhost:8000
Docs: http://localhost:8000/docs
```

## Health Endpoints

```txt
GET /api/v1/healthz
GET /api/v1/readyz
```

`/healthz` checks that the API process is alive.

`/readyz` checks that the API can reach MongoDB.

## Authentication Endpoints

```txt
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET  /api/v1/auth/me
POST /api/v1/media
GET  /api/v1/media/{media_id}
DELETE /api/v1/media/{media_id}
POST /api/v1/feeds/{entity_type}/{post_id}/vote
POST /api/v1/feeds/{entity_type}/{post_id}/repost
GET  /api/v1/users
GET  /api/v1/users/{user_id}
```

### Login

The `identifier` can be:

- An email, for example `agendacultural@news-social.local`.
- A visible handle, for example `@AgendaCultural`.
- A handle without `@`, for example `AgendaCultural`.

Request:

```json
{
  "identifier": "@AgendaCultural",
  "password": "DevPassword123!"
}
```

Response:

```json
{
  "accessToken": "ACCESS_JWT",
  "refreshToken": "REFRESH_JWT",
  "tokenType": "bearer",
  "expiresIn": 900,
  "refreshExpiresIn": 2592000,
  "user": {
    "_id": "USER_ID",
    "displayName": "Agenda Cultural",
    "handle": "@AgendaCultural",
    "initials": "AC",
    "avatarUrl": null,
    "isVerified": false,
    "avatarColor": "#2563eb",
    "coverImage": null,
    "coverAlt": null,
    "bio": null,
    "location": null,
    "website": null,
    "joined": null,
    "stats": {
      "following": 0,
      "followers": 0,
      "news": 0,
      "highlights": 0
    },
    "reputation": 0,
    "highlights": [],
    "tags": []
  }
}
```

### Refresh

Refresh tokens are rotated. After a successful refresh, store the new `refreshToken` and stop using the previous one.

Request:

```json
{
  "refreshToken": "REFRESH_JWT"
}
```

Response:

```json
{
  "accessToken": "NEW_ACCESS_JWT",
  "refreshToken": "NEW_REFRESH_JWT",
  "tokenType": "bearer",
  "expiresIn": 900,
  "refreshExpiresIn": 2592000
}
```

If a revoked refresh token is reused, the token family is revoked.

### Logout

Logout revokes the provided refresh token.

Request:

```json
{
  "refreshToken": "REFRESH_JWT"
}
```

Response:

```json
{
  "message": "Sesión cerrada."
}
```

### Current User

```http
GET /api/v1/auth/me
Authorization: Bearer ACCESS_JWT
```

### User Detail

The user detail endpoint returns the public profile and a preview of up to 10
recent public news documents authored by that user.

```http
GET /api/v1/users/USER_ID
Authorization: Bearer ACCESS_JWT
```

`recentNews` uses the same feed-item shape as `/api/v1/feeds`. If the user has
more news than the preview returns, `hasMoreNews` is `true` and
`recentNewsLimit` reports the preview size.

### Followed Users

The users collection endpoint returns the public profiles followed by the
authenticated user.

```http
GET /api/v1/users
Authorization: Bearer ACCESS_JWT
```

The response has `items` with public user profiles and `count` with the number
of returned users.

## Media Storage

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

### Upload Media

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

## Feed Interactions

Feed interactions are stored in the `feed_interaction` collection.

### Vote

```http
POST /api/v1/feeds/news/POST_ID/vote
Authorization: Bearer ACCESS_JWT
Content-Type: application/json
```

```json
{
  "value": 1
}
```

Use `1` for like and `-1` for dislike. Repeated votes by the same user update
the existing vote and adjust `stats.likes` / `stats.dislikes`.

### Repost

```http
POST /api/v1/feeds/news/POST_ID/repost
Authorization: Bearer ACCESS_JWT
```

Reposts are idempotent for the same user and post. They increment
`stats.retweets` only when the repost becomes active for the first time.

When requesting `GET /api/v1/feeds?source=users`, reposted posts from the
authenticated user and followed users are eligible for the feed. Forum-only
posts are only included if the authenticated user belongs to the post forum.

## MongoDB Collections

### Users

The users collection is configured with `MONGO_USERS_COLLECTION`.

Authentication supports the normalized fields below:

```txt
handleNormalized
emailNormalized
passwordHash
isActive
```

For compatibility with existing imported data, lookup can also use:

```txt
handle
email
```

Recommended user document fields:

```json
{
  "handle": "@AgendaCultural",
  "handleNormalized": "agendacultural",
  "email": "agendacultural@news-social.local",
  "emailNormalized": "agendacultural@news-social.local",
  "passwordHash": "$argon2id$...",
  "isActive": true
}
```

### Refresh Tokens

The refresh-token collection is configured with `MONGO_REFRESH_TOKENS_COLLECTION`.

Stored refresh tokens are hashed with HMAC-SHA256 before being saved. The raw refresh token is only returned to the client.

Main fields:

```txt
userId
jti
familyId
tokenHash
createdAt
expiresAt
revokedAt
replacedByJti
reason
```

Indexes are created on startup for users and refresh tokens.

## Password Hash Utility

Generate an Argon2 hash:

```powershell
python app\utils\generate_password_hash.py "DevPassword123!"
```

Verify a password against an existing hash:

```powershell
python app\utils\generate_password_hash.py "DevPassword123!" --verify "$argon2id$..."
```

Do not store plain-text passwords in MongoDB or seed files.

## Security Notes

- Never commit `.env`.
- Use a strong `JWT_SECRET_KEY` outside local development.
- Store only password hashes, never plain-text passwords.
- Store only refresh-token hashes in MongoDB.
- Never expose `passwordHash`, `emailNormalized`, `handleNormalized`, refresh-token documents, or `isActive` in public API responses.
- Keep access-token lifetimes short and rely on refresh-token rotation for longer sessions.

## Documentation

- CONTRIBUTING.md
- CODE_OF_CONDUCT.md
- SECURITY.md
- DCO
- LICENSE

## License

Licensed under the GNU Affero General Public License v3.0 (AGPL-3.0-or-later).

See the LICENSE file for details.

# 📰 Sunreach (Backend)

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-blue.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-early%20alpha-orange)]()
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**Sunreach Backend** is the backend API powering the **Sunreach** social news platform.

Built with **FastAPI**, **MongoDB**, and modern Python technologies, it provides authentication, business logic, media management, persistence, and the REST API consumed by the frontend application.

The current implemented surface is authentication and session management:

- Login with email, handle with `@`, or handle without `@`.
- Argon2 password verification.
- JWT access tokens.
- Rotating refresh tokens stored in MongoDB.
- Logout by refresh-token revocation.
- Current-user profile lookup with Bearer authentication.

> ⚠️ **Important Notice for Contributors**
> This project is currently in an **early, incomplete, and highly active development phase (Early Alpha)**. Breaking changes may occur while the architecture evolves.
  
## ✨ Features

- JWT authentication
- Refresh token rotation
- MongoDB persistence
- Media management
- Post interactions
- OpenAPI documentation
- Modular architecture

## 🛠️ Tech Stack

- Python 3.13
- FastAPI
- PyMongo Async API
- MongoDB
- Pydantic v2
- Pydantic Settings
- PyJWT
- Argon2 password hashing through `pwdlib[argon2]`
- SlowAPI rate limiting

---

## 🚧 Project Status

Sunreach Backend is currently under active development.

Features, APIs, database schemas, and internal architecture may change before the first stable release.

Community contributions are welcome, although some discussions may take place before large architectural changes are accepted.

---

## 🗺️ System Architecture

To accelerate development and separate concerns cleanly, the ecosystem is decoupled into two dedicated repositories:

1. **Backend (This Repo):** Manages database orchestration, persistent authentication, media handling, and core business logic.
2. **Frontend (Sister Repo):** [Sunreach](https://github.com/marrin27/Sunreach) User interface layers, routing mechanics, view styling, and local feature simulation.

Below is a directory-focused architecture overview showing how parts of the backend interact at runtime.

```mermaid
flowchart TD
  subgraph App
    API["api/<br/>(HTTP routes)"]
    DEP["dependencies/<br/>(Dependency providers)"]
    SRV["services/<br/>(Business logic)"]
    REP["repositories/<br/>(Data access)"]
    DB["database/<br/>(MongoDB)"]
    MODELS["models/<br/>(Pydantic models)"]
    MAPPERS["mappers/<br/>(DTO ↔ Model mapping)"]
    MID["middlewares/<br/>(Request middleware)"]
    CORE["core/<br/>(Configuration & security)"]
    UTILS["utils/<br/>(Shared helpers)"]
    MEDIA["services/media_storage.py<br/>(Storage driver)"]
  end

  API --> DEP
  API --> CORE
  API --> MID

  DEP --> SRV

  SRV --> REP
  SRV --> MAPPERS
  SRV --> MEDIA

  MAPPERS --> MODELS
  REP --> DB

  MEDIA --> Storage[(Local / MinIO / S3)]
```

Flow summary: requests hit `api/`, dependency providers in `dependencies/` wire services, `services/` implement business logic and call `repositories/` to persist data to `database/`. `mappers/` and `models/` handle data transformation, while `core/`, `middlewares/`, and `utils/` provide cross-cutting functionality.

---

## 🗂️ Project Structure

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

## ⚙️ Development Setup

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

## 🌱 Environment Variables

Create a `.env` file in the backend root. Example:

```env
APP_NAME=Sunreach
APP_VERSION=0.1.0
APP_HOST=ip_host
APP_PORT=port_host
APP_RELOAD=Boolean

MONGO_URI=Uri_mongoDB
MONGO_DB_NAME=mongoDB_database_name

MONGO_USERS_COLLECTION=MongoDB_users_collection
MONGO_REFRESH_TOKENS_COLLECTION=MongoDB_refresh_tokens_collection

JWT_SECRET_KEY=JWT_secret_key
JWT_ALGORITHM=JWT_algorithm
ACCESS_TOKEN_EXPIRE_MINUTES=Access_token_expiration_time_in_minutes

CORS_ALLOWED_ORIGINS=CORS_allowed_origins

ABUSE_WINDOW=ABUSE_window
ABUSE_THRESHOLD=ABUSE_threshold
ABUSE_BASE_BAN=ABUSE_base_ban
ABUSE_BAN_FACTOR=ABUSE_ban_factor

```

Generate a local JWT secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Do not use the default or example secret outside local development.

## 🚀 Run the API

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Default local URLs:

```txt
API:  http://localhost:8000
Docs: http://localhost:8000/docs
```

## ❤️ Health Endpoints

```txt
GET /api/v1/healthz
GET /api/v1/readyz
```

`/healthz` checks that the API process is alive.

`/readyz` checks that the API can reach MongoDB.

## 🔐 Authentication Endpoints

```txt
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET  /api/v1/auth/me
POST /api/v1/media
GET  /api/v1/media/{media_id}
DELETE /api/v1/media/{media_id}
POST /api/v1/posts/{entity_type}/{post_id}/vote
POST /api/v1/posts/{entity_type}/{post_id}/repost
GET  /api/v1/users
GET  /api/v1/users/{user_id}
```

### Lists

List responses include `newsCount` (the number of currently available posts
attached to the list) and `preview`. `preview` is the same full post document
shape as `items[].post` from `GET /api/v1/lists/{listId}/posts`; it is `null`
when the list has no available posts.

The `popular` sort ranks posts by the sum of their `likes`, `comments`,
`reposts`, and `views` stats, with publication time as a tie-breaker.

After deploying this metadata change, backfill existing MongoDB list documents
once so their stored `preview` and `newsCount` match the current contents:

```powershell
python scripts\backfill_list_previews.py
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

`recentNews` uses the same post-item shape as `/api/v1/posts`. If the user has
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

## 🖼️ Media Storage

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

## 📰 Post Interactions

Post interactions are stored in the `post_interaction` collection.

### Vote

```http
POST /api/v1/posts/news/POST_ID/vote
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
POST /api/v1/posts/news/POST_ID/repost
Authorization: Bearer ACCESS_JWT
```

Reposts are idempotent for the same user and post. They increment
`stats.retweets` only when the repost becomes active for the first time.

When requesting `GET /api/v1/posts?source=users`, reposted posts from the
authenticated user and followed users are eligible for the post. Forum-only
posts are only included if the authenticated user belongs to the post forum.

## 🗄️ MongoDB Collections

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

## 🔒 Security Notes

- Never commit `.env`.
- Use a strong `JWT_SECRET_KEY` outside local development.
- Store only password hashes, never plain-text passwords.
- Store only refresh-token hashes in MongoDB.
- Never expose `passwordHash`, `emailNormalized`, `handleNormalized`, refresh-token documents, or `isActive` in public API responses.
- Keep access-token lifetimes short and rely on refresh-token rotation for longer sessions.

---

## 🤝 Code Quality & Contribution Policies

We welcome community contributions to improve Sunreach Backend.

Before opening a Pull Request, please ensure:

- Run `ruff check .` successfully.
- Run `python -m pytest` successfully.
- Keep commits signed using the Developer Certificate of Origin (DCO).
- Follow the project's `CODE_OF_CONDUCT.md`.
- Report security issues according to `SECURITY.md`.
  
---

## 📚 Documentation

- CONTRIBUTING.md
- CODE_OF_CONDUCT.md
- SECURITY.md
- AUTHORS.md
- DCO
- LICENSE

## 📄 License & Shared Ownership

This project is open-source software distributed under the terms of the **GNU AGPL v3 (Affero General Public License)**.

- **Authorship Rights:** You maintain individual ownership of your specific contributions, and your profile will be recorded inside `AUTHORS.md`.
- **Contributions:** By contributing to this project, you agree that your contributions will be licensed under the GNU AGPL v3 (or any later version), while retaining copyright over your own contributions.
- **Copyleft Security:** Under AGPL v3 terms, anyone hosting a modified version of this frontend or its companion backend as a network service **is legally bound to make their source code adjustments publicly available**.
- Full text documentation can be read inside the `LICENSE` file.

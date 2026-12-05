# 📰 Sunreach (Backend)

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-blue.svg)](LICENSE)
![Status](https://img.shields.io/badge/status-early%20alpha-orange)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**Sunreach Backend** is the backend API powering the **Sunreach** social news platform.

Built with **FastAPI**, **MongoDB**, and modern Python technologies, it provides authentication, business logic, media management, persistence, and the REST API consumed by the frontend application.

The implemented surface covers:

- **Authentication and sessions:** login with email, handle with `@`, or handle without `@`; Argon2 password verification; JWT access tokens; rotating refresh tokens stored in MongoDB; logout by refresh-token revocation; current-user lookup with Bearer authentication.
- **Users and posts:** public profiles, followed users (full and compact), public post detail, and post interactions (votes and reposts).
- **Forums, search and explore:** joined/discoverable forums and their posts, forum/people/news search, trends with a temporary post selection, notifications and viewing history.
- **Media:** upload, metadata and deletion through a storage abstraction.
- **Lists:** user lists, saved public lists, and sorted, paginated list posts with a stored preview and post count.

> ⚠️ **Important Notice for Contributors**
> This project is currently in an **early, incomplete, and highly active development phase (Early Alpha)**. Breaking changes may occur while the architecture evolves.
  
## ✨ Features

- JWT authentication
- Refresh token rotation
- MongoDB persistence
- Media management
- Post interactions
- User lists (own and saved) with sorted, paginated posts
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
- Cursor-based pagination for posts, forums, and user posts

---

## 🚧 Project Status

Sunreach Backend is currently under active development.

Features, APIs, database schemas, and internal architecture may change before the first stable release.

Community contributions are welcome, although some discussions may take place before large architectural changes are accepted.

---

## 🗺️ System Architecture

To accelerate development and separate concerns cleanly, the ecosystem is decoupled into two dedicated repositories:

1. **Backend (This Repo):** Manages database orchestration, persistent authentication, media handling, and core business logic.
2. **Frontend (Sister Repo):** [Sunreach](https://github.com/marrin27/Sunreach) User interface layers, routing mechanics and view styling; it reads all of its data from this API.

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
|       |-- explore.py
|       |-- featured_sources.py
|       |-- forums.py
|       |-- health.py
|       |-- history.py
|       |-- lists.py
|       |-- media.py
|       |-- notifications.py
|       |-- post.py
|       |-- router.py
|       |-- search.py
|       `-- users.py
|-- core/
|   |-- config.py
|   `-- security.py
|-- database/
|   `-- mongodb.py
|-- dependencies/
|   |-- auth.py
|   |-- mongodb.py
|   `-- services.py
|-- middlewares/
|   |-- IPBlocking/
|   |   `-- anti_abuse.py
|   |-- logs/
|   |   |-- errors.py
|   |   `-- logging.py
|   `-- __init__.py
|-- mappers/
|   |-- post_mapper.py
|   `-- user_mapper.py
|-- models/
|   |-- auth.py
|   |-- list.py
|   |-- media.py
|   |-- post.py
|   |-- post_interaction.py
|   `-- user.py
|-- repositories/
|   |-- lists_repository.py
|   |-- media_repository.py
|   |-- post_comments_repository.py
|   |-- post_interactions_repository.py
|   |-- post_repository.py
|   |-- refresh_tokens_repository.py
|   |-- subscriptions_repository.py
|   `-- users_repository.py
|-- services/
|   |-- auth_service.py
|   |-- firebase.py
|   |-- list_service.py
|   |-- media_service.py
|   |-- media_storage.py
|   |-- news_reputation.py
|   |-- post_interaction_service.py
|   |-- post_service.py
|   |-- rate_limit.py
|   `-- user_service.py
`-- utils/
    |-- normalization.py
    |-- post_cursor.py
    `-- temporal/
        `-- generate_password_hash.py
scripts/
|-- backfill_list_previews.py
|-- backfill_news_reputation_scores.py
|-- migrate_user_stats.py
`-- seed_database.py
tests/
```

The tree lists the main modules and is not exhaustive: additional modules follow the same layout.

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
# Application
APP_NAME=Sunreach
APP_VERSION=0.1.0
APP_HOST=0.0.0.0
APP_PORT=8000
APP_RELOAD=true

ENVIRONMENT=development
DEBUG=true

API_V1_PREFIX=/api/v1

# MongoDB
MONGO_URI=Uri_mongoDB
MONGO_DB_NAME=news_social_app

MONGO_USERS_COLLECTION=users
MONGO_REFRESH_TOKENS_COLLECTION=refresh_tokens
MONGO_POSTS_COLLECTION=posts
MONGO_FOLLOWS_COLLECTION=follows
MONGO_FORUM_MEMBERSHIPS_COLLECTION=forum_memberships
MONGO_FORUMS_COLLECTION=forums
MONGO_MEDIA_COLLECTION=media
MONGO_POST_INTERACTIONS_COLLECTION=post_interactions
MONGO_POST_COMMENTS_COLLECTION=post_comments
MONGO_SAVED_LISTS_COLLECTION=saved_lists
MONGO_LIST_POSTS_COLLECTION=list_posts
MONGO_USER_LISTS_COLLECTION=user_lists

# JWT
JWT_SECRET_KEY=JWT_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=30

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000

# Anti-abuse / rate limiting
ABUSE_WINDOW=60
ABUSE_THRESHOLD=100
ABUSE_BASE_BAN=300
ABUSE_BAN_FACTOR=2
RATE_LIMIT=100/minute

# External services
FIREBASE_ENABLED=false
GOOGLE_APPLICATION_CREDENTIALS=

# Media storage
STORAGE_DRIVER=local
# ⚠️ Must match the frontend's VITE_MEDIA_ORIGIN exactly (see frontend .env.example).
PUBLIC_BASE_URL=http://localhost:8000
LOCAL_MEDIA_DIR=.dev-media
LOCAL_MEDIA_ROUTE=/simulated-media
MAX_MEDIA_SIZE_BYTES=209715200

# MinIO / S3-compatible (prepared for later)
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=devuser
MINIO_SECRET_KEY=devpassword
MINIO_BUCKET=media
MINIO_SECURE=false
MEDIA_URL_TTL_MINUTES=30
```

The full set of variables with defaults is also available in `.env.example`. Copy it to `.env` and adjust the values to match your local setup. Never commit real credentials.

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
POST   /api/v1/auth/login
POST   /api/v1/auth/refresh
POST   /api/v1/auth/logout
GET    /api/v1/auth/me

POST   /api/v1/media
GET    /api/v1/media/{media_id}
DELETE /api/v1/media/{media_id}

POST   /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/vote
DELETE /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/vote
POST   /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/repost

GET    /api/v1/users
GET    /api/v1/users/following
GET    /api/v1/users/{user_id}
```

All auth endpoints except `GET /api/v1/auth/me` are public. `GET /api/v1/auth/me` requires Bearer authentication.

### Lists

```txt
POST   /api/v1/lists
GET    /api/v1/lists
POST   /api/v1/lists/{listId}
DELETE /api/v1/lists/{listId}
GET    /api/v1/lists/{listId}/posts
POST   /api/v1/lists/{listId}/posts/{postId}
PATCH  /api/v1/lists/{listId}/posts/{postId}/position
DELETE /api/v1/lists/{listId}/posts/{postId}
```

All list endpoints require Bearer authentication.

- `POST /lists` creates a list. The body has `name`, `description` (a string, empty by default), `visibility` (`public` or `private`, default `private`) and `defaultSort` (default `manual`).
- `GET /lists` returns `{ items, count }` with the authenticated user's own lists plus the public lists they saved.
- `POST /lists/{listId}` saves a public list created by another user; `DELETE /lists/{listId}` deletes an owned list or removes a saved one.
- `GET /lists/{listId}/posts` accepts `sort`, `limit` (1-50, default 20) and `skip`, and returns `{ items, count, limit, skip }`.
- `PATCH .../position` sets a post's `position`, which is numeric and may be fractional.

`sort` and `defaultSort` accept `recent`, `oldest`, `addedRecent`, `addedFirst`, `popular` and `manual`. The backend applies the sort before paginating; clients should render the returned order.

List responses include `newsCount` (the number of currently available posts
attached to the list) and `preview`. `preview` is the same full post document
shape as `items[].post` from `GET /api/v1/lists/{listId}/posts`; it is `null`
when the list has no available posts.

The `popular` sort ranks posts by the sum of their `likes`, `comments`,
`reposts`, and `views` stats, with publication time as a tie-breaker.

Every list response includes `createdBy`, the list creator's public identity in
the same compact shape used by discovery
(`{id, handle, displayName, initials, avatarUrl, bio}`), next to
`createdByUserId`. `handle` is stored without a leading `@`; clients add it when
rendering and derive "current user" by comparing `createdBy.id` with the
authenticated id. `createdBy` is `null` when the creator document cannot be
resolved.

Lists created through the API keep `preview` and `newsCount` up to date when a
post is added, removed or reordered. Lists written directly to MongoDB (seed or
import data, or lists that predate this metadata) do not have them, so backfill
those documents once after importing or deploying so their stored `preview` and
`newsCount` match the current contents:

```powershell
python scripts\backfill_list_previews.py
```

Run it against the database you want to repair. Because `preview` is stored, the stats inside it are a snapshot taken when the list last changed.

### Login

The `identifier` can be:

- An email, for example `agendacultural@news-social.local`.
- A visible handle, for example `@AgendaCultural`.
- A handle without `@`, for example `AgendaCultural`.

The optional `remember` field (default `true`) controls whether the refresh-token cookie persists beyond the browser session.

Request:

```json
{
  "identifier": "@AgendaCultural",
  "password": "DevPassword123!",
  "remember": true
}
```

Response:

```json
{
  "accessToken": "ACCESS_JWT",
  "tokenType": "bearer",
  "expiresIn": 900,
  "user": {
    "_id": "USER_ID",
    "displayName": "Agenda Cultural",
    "handle": "AgendaCultural",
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
      "posts": 0,
      "forumMemberships": 0
    },
    "reputation": 0,
    "highlights": [],
    "tags": []
  }
}
```

The refresh token is set as an HttpOnly cookie (not returned in the JSON body).

### Refresh

Refresh tokens are rotated. The refresh token is sent as an HttpOnly cookie (`refreshToken`), not in the request body. After a successful refresh, store the new `refreshToken` cookie value and stop using the previous one.

Request:

```http
POST /api/v1/auth/refresh
Cookie: refreshToken=REFRESH_JWT
```

Response:

```json
{
  "accessToken": "NEW_ACCESS_JWT",
  "tokenType": "bearer",
  "expiresIn": 900,
  "refreshExpiresIn": 2592000
}
```

If a revoked refresh token is reused, the token family is revoked.

### Logout

Logout revokes the refresh token carried by the `refreshToken` HttpOnly cookie and clears it.

Request:

```http
POST /api/v1/auth/logout
Cookie: refreshToken=REFRESH_JWT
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

`recentNews` only contains news published in the user's own container
(`container.type = "user"`, global scope). News the user wrote inside a forum
belongs to that forum and is never listed on the public profile.

Post detail routes for forums (`/f/{forumRef}/...`) accept either the forum
`routeSlug` or its `_id`; when a forum has no slug the API emits the `_id` as
the route segment, so both must resolve.

### Followed Users

The users collection endpoint returns the public profiles followed by the
authenticated user.

```http
GET /api/v1/users
Authorization: Bearer ACCESS_JWT
```

The response has `items` with public user profiles and `count` with the number
of returned users.

For avatar bars and filters that only need identity, use the compact variant:

```http
GET /api/v1/users/following
Authorization: Bearer ACCESS_JWT
```

It returns `{ "items": [{ "id", "handle", "displayName", "avatarUrl" }], "count": N }`
for the same users, without stats, bio, cover or tags. `handle` is returned
without a leading `@`.

`GET /api/v1/users/{userId}` returns `stats.forumMemberships` as stored in the
user document. Like the other `stats` values (`followers`, `following`, `posts`)
it is a synthetic figure written by the user generator, not derived from the
`forum_memberships` collection. `stats.posts` is the total number of published
posts (news and opinions together), matching the "Posts" label in the UI.

Databases seeded before this rename still hold `stats.news` and
`stats.highlights`. Either re-seed `users`, or run
`python scripts/migrate_user_stats.py [--dry-run]` (idempotent: renames
`stats.news` to `stats.posts` and drops `stats.highlights`).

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

Forum posts are exclusive: `source=global` and the news search never return
posts whose `container.type` is `forum`. They appear in the forum detail
(`GET /forums/{forumId}/posts`) and, for forums the user belongs to, in
`source=forums`.

### Public Post Detail

```http
GET /api/v1/posts/{scope}/{ownerSlug}/{postType}/{publicId}
```

This endpoint does not require authentication.

- `scope` is `u` for user-owned posts or `f` for forum-owned posts.
- `ownerSlug` is the owner's handle without `@` (matched case-insensitively) for `u`, or the forum route slug for `f`.
- `postType` is `news` or `opinion`.
- The owner must exist and, for users, be active. Otherwise the API answers `404` (`User not found.`); a post that does not exist or is not public answers `404` (`Post not found.`).

## 📰 Posts Feed

The personalized feed endpoint returns posts for the authenticated user:

```http
GET /api/v1/posts?source=users&types=news&limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

Query parameters:

- `source` — `global`, `users`, or `forums` (default `global`).
- `types` — repeatable: `news` and/or `opinion`.
- `limit` — `1` to `50` (default `20`).
- `cursor` — pagination cursor returned by the previous response.

Response uses cursor-based pagination:

```json
{
  "items": [...],
  "nextCursor": "CURSOR_OR_NULL",
  "hasMore": true,
  "limit": 20,
  "source": "users",
  "types": ["news"]
}
```

## ✍️ Post Creation

Create a unified post document:

```http
POST /api/v1/posts
Authorization: Bearer ACCESS_JWT
Content-Type: application/json
```

Request body:

```json
{
  "type": "news",
  "text": "Post content",
  "container": { "type": "user", "id": "USER_ID" },
  "visibility": { "scope": "global" },
  "attachments": { "links": [], "media": [] },
  "status": "published"
}
```

## 💬 Post Comments

List parent comments for a public post:

```http
GET /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/comments?limit=10&cursor=...
Authorization: Bearer ACCESS_JWT
```

List replies for one parent comment:

```http
GET /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/comments/{commentId}/replies?limit=10&cursor=...
Authorization: Bearer ACCESS_JWT
```

Both use cursor-based pagination (`limit` `1`–`50`, default `10`).

Each parent comment in the first list embeds a preview of its replies:
`replies` (up to 3, oldest first), `repliesLimit`, `repliesNextCursor` and
`hasMoreReplies`. Use the `/replies` endpoint with `repliesNextCursor` to load
the rest. Replies are single-level: a reply's `parentComment` is its parent
comment id.

> There is no endpoint yet to create comments or replies (`POST .../comments`).
> The frontend keeps the composers visible and shows a "pending endpoint"
> notice; anything typed there is not saved.

## 🏛️ Forums

All forums are public to authenticated users.

```http
GET /api/v1/forums                      # forums joined by the user (with isMember)
GET /api/v1/forums/discover?limit=...   # forums to discover
GET /api/v1/forums/{idOrSlug}           # one forum by backend id or route slug
GET /api/v1/search/forums?q=...         # search over every forum
GET /api/v1/forums/{forumId}/posts?types=news&limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

`GET /forums/{forumId}/posts` lists the visible posts published in a forum.
News are visible to anyone entering the forum; forum-only opinions require
membership.

## 🔥 Explore and Trends

```http
GET /api/v1/explore/timelines?tabId=for-you&limit=50
GET /api/v1/explore/top-trends?limit=3
GET /api/v1/explore/trends/{trendId}/posts?limit=20
Authorization: Bearer ACCESS_JWT
```

Trends do not store their posts yet (they will be AI-generated). While that does
not exist, `GET /explore/trends/{trendId}/posts` returns a temporary selection of
public news outside forums, in this order: posts listed in the trend's optional
`postIds` field, posts whose text mentions words of the trend `topic`, and
recent public news (rotated by a hash of the trend id, so each trend shows a
different but stable set). The response uses the `PostItem` envelope
(`items`, `hasMore: false`, `nextCursor: null`). When trends get a real post
association, only the selection in `PostService.list_topic_posts` needs to be
replaced.

## ⭐ Featured Sources

List up to three active registered users with public profiles:

```http
GET /api/v1/featured-sources
Authorization: Bearer ACCESS_JWT
```

## 👤 User Posts

List visible posts published in a user's profile container:

```http
GET /api/v1/users/{userId}/posts?types=news&limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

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

### List Documents

List documents use string `_id` values and these fields:

```txt
_id
name
description
visibility        (public | private)
defaultSort       (manual | recent | oldest | addedRecent | addedFirst | popular)
createdByUserId
createdAt
updatedAt
preview
newsCount
```

Saved lists link a user to another user's public list (`userId`, `listId`, `savedAt`), and list posts link a post to a list (`listId`, `postId`, `addedAt`, `position`). Documents written directly to MongoDB must use a `defaultSort` the API accepts; any other value fails response validation.

### Posts

Post documents use string `_id` values. Key fields:

```txt
_id
entityType       (news | opinion)
publicId
container        { type: "user" | "forum", id: STRING }
visibility       { scope: "global" | "followers" | "forum" }
text
authorId
publishedAt
status
stats            { likes, dislikes, reposts, comments, views }
attachments      { links: [], media: [] }
newsData | opinionData
createdAt
updatedAt
```

### Follows

```txt
_id
followerId
followedId
createdAt
```

The `follows` collection uses `followerId`/`followedId` field names consistently
across backend, seed, and frontend. There is no `status` field: every stored
relationship counts as active. Legacy documents carrying `status` can be
migrated with `scripts/migrate_follows_schema.py`.

### Forum Memberships

```txt
_id
userId
forumId
memberSince
role
status
```

Forum memberships carry a `status` field. Seed values are `active` (87),
`pending` (15), `left` (14), and `banned` (12). Only documents whose status is
in `ACTIVE_MEMBERSHIP_STATUSES` (`active`, `accepted`, `member`, `joined`) are
treated as active.

### Forums

```txt
_id
title
routeSlug
description
bannerUrl
bannerAlt
memberCount
discussionCount
tabs
rules
bannedProfiles
createdByUserId
createdAt
```

### Trends

```txt
_id
tabId
order
topic
description
media
mediaAlt
mentionsCount
mentionsUnit
activityLabel
voices          (handles)
postIds         (optional: posts attached to the trend, shown first)
```

### Media

```txt
_id
original_filename
content_type
size_bytes
sha256
url
status          (ready | deleted)
created_at
```

### Post Interactions

```txt
_id
userId
postId
entityType      (news | opinion)
kind            (vote | repost)
value           (1 | -1)
createdAt
updatedAt
```

### Post Comments

```txt
_id
postId
authorId
parentComment
text
attachments     { links: [], media: [] }
likes
dislikes
intent
isVerified
mode
positionId
createdAt
updatedAt
```

### Saved Lists

```txt
_id
userId
listId
savedAt
```

### List Posts

```txt
_id
listId
postId
addedAt
position
```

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

## 🌱 Database Seed

The `seed_database.py` script imports every collection from JSON files located
under `collections/` in the correct dependency order. It is **repeatable**:
each collection is cleared and re-seeded (`delete_many` + `insert_many`), so
re-running the script produces the same final state regardless of prior runs.
After seeding, it recreates all indexes via the same `create_mongodb_indexes`
routine used at startup, then backfills `preview` and `newsCount` on every list.

```powershell
python scripts\seed_database.py
```

Optional flags:

- `--collections-dir PATH` — directory containing one JSON file per collection
  (default: `collections`).
- `--dry-run` — print what would be seeded without writing to MongoDB.
- `--no-backfill` — skip the list preview/newsCount backfill after seeding.
- `--force` — allow seeding against a non-local MongoDB (destructive; refused
  by default).

**Local-only by default.** The script inspects `MONGO_URI` and refuses to run
against a non-local host unless `--force` is passed. It prints the target
database and per-collection document counts before making any change.

The collections directory must contain one JSON file per collection. Each file
is either a top-level JSON array of documents or an object with a single key
holding the array (e.g. `{"users": [...]}`). The filename determines the
collection name (e.g. `users.json` → `users` collection).

Insertion order (dependency-respecting):

1. `forums`
2. `users`
3. `follows`
4. `forum_memberships`
5. `posts`
6. `media`
7. `post_interactions`
8. `post_comments`
9. `user_lists`
10. `saved_lists`
11. `list_posts`

After seeding, the script backfills `preview` and `newsCount` on every list so
their stored metadata matches the current contents. Collections not present in
the directory are silently skipped.

### Seed Migration Plan (B4 — proposal, not executed)

The `collections/` directory currently lives in the frontend repository and is
shared between the frontend repo and the backend seed. The migration plan is:

1. **Move `collections/` to the backend repository** as the canonical seed
   source. Each JSON file maps to one collection (filename → collection name).
2. **Field naming:** the `follows` collection uses `followerId`/`followedId`
   (not `follower`/`following`/`followingId`); the unique index is on those two
   fields.
3. **Make generators deterministic** — fixed seed, stable IDs derived from
   natural keys — so the seed is idempotent and tests are reproducible.
4. **Frontend keeps only minimal test fixtures** under `tests/fixtures/`
   (small, hand-written JSON for unit tests). The frontend no longer reads
   `collections/` at runtime.
5. **Run `seed_database.py` once** after the move to populate MongoDB. Re-run
   whenever the seed data changes.

This is not executed yet. The `collections/` move is still pending.

## 📝 v0 Provisional Endpoints

The v0 provisional endpoint contracts live in a standalone document:
[`docs/v0-provisional-endpoints.md`](docs/v0-provisional-endpoints.md).

These endpoints are **provisional v0**. They are read-only over seeded data
(except `history`, which supports writes) and are what the frontend uses for
discovery, notifications, trends and activity history. The frontend consumes
them as-is; the backend will not change them without prior notice.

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
- [docs/v0-provisional-endpoints.md](docs/v0-provisional-endpoints.md) — v0 provisional endpoint contracts

## 📄 License & Shared Ownership

This project is open-source software distributed under the terms of the **GNU AGPL v3 (Affero General Public License)**.

- **Authorship Rights:** You maintain individual ownership of your specific contributions, and your profile will be recorded inside `AUTHORS.md`.
- **Contributions:** By contributing to this project, you agree that your contributions will be licensed under the GNU AGPL v3 (or any later version), while retaining copyright over your own contributions.
- **Copyleft Security:** Under AGPL v3 terms, anyone hosting a modified version of this frontend or its companion backend as a network service **is legally bound to make their source code adjustments publicly available**.
- Full text documentation can be read inside the `LICENSE` file.

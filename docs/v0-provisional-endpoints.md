# Sunreach Backend — v0 Provisional Endpoints

These contracts are **provisional v0**. They exist to unblock frontend discovery,
notifications, and activity history while the backend migrates away from local
mock data. The frontend consumes them as-is; the backend will not change them
without prior notice.

Route names follow the paths the frontend already calls, unless a technical
justification is documented below. Responses are shaped from the real entity
models (`app/models/`), not from mock adapters, and every post carries its
author identity inline so the frontend does not hydrate from fixtures.

## search/news

Search news/opinion posts by text.

```http
GET /api/v1/search/news?q=QUERY&limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Query** | `q` (1–200 chars, required) |
| **Pagination** | Cursor-based; `limit` 1–50 (default 20), `cursor` from previous response |
| **Order** | `publishedAt` descending, then `_id` descending |
| **Matching** | Case-insensitive substring match on the post `text` field |
| **Response** | `{"items": [PostItem], "nextCursor": "..." \| null, "hasMore": bool, "limit": int, "source": "search", "types": ["news"]}` |
| **PostItem** | `entityType, entityId, publicId, publishedAt, entity, author: {id, displayName, handle, initials, avatarUrl, avatarColor, isVerified}, forum: {...} \| null` |
| **Errors** | `401` missing/invalid token; `400` missing `q`, invalid cursor/limit |

## search/people

Search users by handle or display name.

```http
GET /api/v1/search/people?q=QUERY&limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Query** | `q` (1–200 chars, required) |
| **Pagination** | Cursor-based; `limit` 1–50 (default 20), `cursor` from previous response |
| **Order** | `reputation` descending, then `_id` ascending |
| **Matching** | Case-insensitive substring match on `handle` and `displayName` |
| **Response** | `{"items": [PublicUserProfile], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}` |
| **Errors** | `401` missing/invalid token; `400` missing `q`, invalid cursor/limit |

## explore/timelines

Curated timelines (v0: read-only over seeded data).

```http
GET /api/v1/explore/timelines?limit=10
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Pagination** | `limit` 1–50 (default 10); no cursor |
| **Response** | `{"items": [{"id": str, "title": str, "description": str, "postCount": int, "score": int}], "limit": int}` |
| **Errors** | `401` missing/invalid token |

## explore/top-trends

Top trending topics (v0: read-only over seeded data).

```http
GET /api/v1/explore/top-trends?limit=10
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Pagination** | `limit` 1–50 (default 10); no cursor |
| **Order** | By aggregate engagement (likes + comments + reposts + views) descending |
| **Response** | `{"items": [{"topic": str, "postCount": int, "score": int}], "limit": int}` |
| **Errors** | `401` missing/invalid token |

## notifications

User notifications (v0: read-only over seeded data).

```http
GET /api/v1/notifications?limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Pagination** | Cursor-based; `limit` 1–50 (default 20), `cursor` from previous response |
| **Order** | `createdAt` descending, then `_id` descending |
| **Response** | `{"items": [Notification], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}` |
| **Notification shape** | `{_id, type, title, body, postId?, read, createdAt}` |
| **Errors** | `401` missing/invalid token; `400` invalid cursor/limit |

## history

User viewing history. One record per `(userId, postId)`; revisiting a post
updates `viewedAt`.

```http
POST   /api/v1/history
GET    /api/v1/history?limit=20&cursor=...
DELETE /api/v1/history/{postId}
DELETE /api/v1/history
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Schema** | `{_id, userId, postId, viewedAt, source?}` |
| **POST body** | `{postId: str, source?: "feed"\|"profile"\|"search"\|"direct"}` |
| **GET pagination** | Cursor-based; `limit` 1–50 (default 20), `cursor` from previous response |
| **GET order** | `viewedAt` descending, then `_id` descending |
| **GET response** | `{"items": [HistoryItem], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}` |
| **HistoryItem shape** | `{_id, postId, viewedAt, post: PostItem \| null}` — `post` is `null` (no error) if the post is no longer visible |
| **DELETE {postId}** | Removes the single history entry for the authenticated user and that post |
| **DELETE (no postId)** | Removes all history entries for the authenticated user |
| **Errors** | `401` missing/invalid token; `404` post not found on POST (does not create an entry); `400` invalid cursor/limit |
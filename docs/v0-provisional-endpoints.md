# Sunreach Backend — v0 Provisional Endpoints

These contracts are **provisional v0**. They serve frontend discovery, trends,
notifications, and activity history. The frontend consumes them as-is; the
backend will not change them without prior notice.

Route names follow the paths the frontend already calls, unless a technical
justification is documented below. Responses are shaped from the real entity
models (`app/models/`), and every post carries its
author identity inline so the frontend does not hydrate from fixtures.

All endpoints in this document require `Authorization: Bearer ACCESS_JWT`.
A missing or invalid token answers `401`.

Pagination cursors are opaque strings. Send them back as `cursor` exactly as
received; a malformed cursor answers `400`. Query values outside their declared
bounds (for example `limit=0` or a missing `q`) are rejected by FastAPI with
`422`.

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
| **Matching** | Case-insensitive substring match on the post `text` field; only published `news` with `visibility.scope = global`, outside forums (`container.type` is not `forum`), whose author is active |
| **Response** | `{"items": [PostItem], "nextCursor": "..." \| null, "hasMore": bool, "limit": int, "source": "global", "types": ["news"]}` |
| **PostItem** | `{entityType, entityId, publicId, publishedAt, entity, author: {id, displayName, handle, initials, avatarUrl, avatarColor, isVerified} \| null, forum: {id, title, routeSlug, bannerUrl, bannerAlt} \| null}` |
| **Errors** | `401` missing/invalid token; `400` invalid cursor; `422` missing `q` or out-of-range `limit` |

`source` is always `"global"` because the response reuses the feed envelope.
`types` is always `["news"]`.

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
| **Order** | `reputation` descending (missing reputation counts as 0), then normalized handle ascending |
| **Matching** | Case-insensitive substring match on the handle and on `displayName` |
| **Response** | `{"items": [FeaturedSource], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}` |
| **FeaturedSource** | `{id, handle, displayName, initials, avatarUrl, bio}` |
| **Errors** | `401` missing/invalid token; `400` invalid cursor; `422` missing `q` or out-of-range `limit` |

`FeaturedSource.handle` is returned **without** a leading `@`, as stored.

## explore/timelines

Curated timelines (v0: read-only over seeded data).

```http
GET /api/v1/explore/timelines?tabId=for-you&limit=50
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Query** | `tabId` (optional, max 64 chars: only return the trends of this tab); `limit` 1–50 (default 50) |
| **Pagination** | `limit` only; no cursor |
| **Order** | Tab, then stored position (`order`) |
| **Response** | `{"items": [Trend], "limit": int}` |
| **Trend** | `{_id, tabId, order, topic, description, media, mediaAlt, mentionsCount, mentionsUnit, activityLabel, voices: [FeaturedSource]}` |
| **Errors** | `401` missing/invalid token; `422` out-of-range `limit` |

`voices` only includes handles that resolve to active users.

## explore/top-trends

Top trending topics (v0: read-only over seeded data).

```http
GET /api/v1/explore/top-trends?limit=3
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Query** | `limit` 1–50 (default 3) |
| **Pagination** | `limit` only; no cursor |
| **Selection** | Most mentioned trends of the `for-you` tab |
| **Response** | `{"items": [Trend], "limit": int}` — same `Trend` shape as `explore/timelines` |
| **Errors** | `401` missing/invalid token; `422` out-of-range `limit` |

## explore/trends/{trendId}/posts

News shown in a trend detail. Temporary selection until trends are AI-generated.

```http
GET /api/v1/explore/trends/TREND_ID/posts?limit=20
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Query** | `limit` 1–50 (default 20) |
| **Pagination** | `limit` only; `hasMore` is always `false`, `nextCursor` is `null` |
| **Selection** | In order: posts listed in the trend's optional `postIds`; posts whose `text` mentions words (4+ letters, up to 6) of the trend `topic`; recent public news rotated by a hash of the trend id. Only published, global `news` outside forums with an active author |
| **Response** | `{"items": [PostItem], "nextCursor": null, "hasMore": false, "limit": int, "source": "global", "types": ["news"]}` |
| **Errors** | `401` missing/invalid token; `404` unknown trend; `422` out-of-range `limit` |

## users/following

Followed users in compact form (avatar bars and filters).

```http
GET /api/v1/users/following
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Response** | `{"items": [{id, handle, displayName, avatarUrl}], "count": int}` |
| **Order** | Order in which the follows are stored |
| **Errors** | `401` missing/invalid token |

`handle` is returned without a leading `@`. For full profiles use `GET /users`.

## search/forums

Search forums by title or description over **every** forum (not only joined ones).

```http
GET /api/v1/search/forums?q=QUERY&limit=20
Authorization: Bearer ACCESS_JWT
```

| Field | Value |
|-------|-------|
| **Auth** | Required (Bearer) |
| **Query** | `q` (1–200 chars, required); `limit` 1–50 |
| **Response** | `{"items": [Forum], "count": int}` — each forum carries `isMember` |
| **Errors** | `401` missing/invalid token; `422` missing `q` or out-of-range `limit` |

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
| **Order** | `occurredAt` descending (missing dates last), then `_id` descending |
| **Response** | `{"items": [Notification], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}` |
| **Notification** | `{_id, type, eventText, occurredAt, source, actor, post, reply}` |
| **Notification.source** | `{kind, postId?, commentId?, replyId?}` |
| **Notification.actor** | `FeaturedSource \| null` |
| **Notification.post** | `PostItem \| null` — `null` when the post is no longer visible |
| **Notification.reply** | `{id, text, createdAt, author: FeaturedSource \| null} \| null` |
| **Errors** | `401` missing/invalid token; `400` invalid cursor; `422` out-of-range `limit` |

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
| **Stored schema** | `{_id, userId, postId, viewedAt}` |
| **POST body** | `{postId: str}` (1–64 chars) |
| **POST response** | `200` `{"postId": str, "viewedAt": ISO-8601}` |
| **GET pagination** | Cursor-based; `limit` 1–50 (default 20), `cursor` from previous response |
| **GET order** | `viewedAt` descending, then `_id` descending |
| **GET response** | `{"items": [HistoryItem], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}` |
| **HistoryItem shape** | `{_id, postId, viewedAt, post: PostItem \| null}` — `post` is `null` (no error) if the post is no longer visible |
| **DELETE {postId}** | Removes the single history entry for the authenticated user and that post (idempotent, `204`) |
| **DELETE (no postId)** | Removes all history entries for the authenticated user (`204`) |
| **Errors** | `401` missing/invalid token; `404` post not found or not visible on POST (no entry is created); `400` invalid cursor; `422` invalid body or out-of-range `limit` |

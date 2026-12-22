# API Reference

All endpoints live under `/api/v1`. Interactive OpenAPI docs: `http://localhost:8000/docs`.
Conventions shared by the authenticated endpoints:

- Send `Authorization: Bearer ACCESS_JWT`. A missing or invalid token answers `401`.
- Pagination cursors are opaque strings: send them back as `cursor` exactly as received. A malformed cursor answers `400`.
- Query values outside their declared bounds (for example `limit=0` or a missing `q`) are rejected by FastAPI with `422`.
- Every post carries its author identity inline (`PostItem.author`), so clients do not need to hydrate users separately.
- Handles are returned without a leading `@`, as stored.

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
```

All auth endpoints except `GET /api/v1/auth/me` are public. `GET /api/v1/auth/me`
requires Bearer authentication.

## 🔒 Other Protected Endpoints

These endpoint groups also require Bearer authentication:

```txt
POST   /api/v1/media
GET    /api/v1/media/{media_id}
DELETE /api/v1/media/{media_id}

POST   /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/vote
DELETE /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/vote
POST   /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/repost

GET    /api/v1/users
GET    /api/v1/users/following
GET    /api/v1/users/{user_id}
GET    /api/v1/users/{userId}/lists
```

`GET /users/{userId}/lists` accepts a user id or a handle and returns
`{ items, count }` with the **public** lists that user created (the same list
shape as `GET /lists`). Private lists never appear, whoever asks; an unknown
user answers 404.

### Lists

```txt
POST   /api/v1/lists
GET    /api/v1/lists
GET    /api/v1/lists/{listId}
PATCH  /api/v1/lists/{listId}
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
- `GET /lists/{listId}` returns one list's metadata (the same shape as an item of `GET /lists`) when the requester may read it: public lists are readable by any authenticated user, while private lists are readable only by their owner (`403` otherwise). This lets a client open a public list that is neither the user's own nor saved, for example from another profile.
- `PATCH /lists/{listId}` partially updates a list the requester created (`403` otherwise). The body accepts any of `name` (not blank), `description`, `visibility` and `defaultSort`, and at least one is required (`422` otherwise). It returns the updated list. Making a list private hides it from users who had saved it. Clients also use it to persist the sort chosen in an owned private list lazily, when the user leaves the list; sorting in public or saved lists is a transient view choice and is never sent.
- `POST /lists/{listId}` saves a public list created by another user; `DELETE /lists/{listId}` deletes an owned list or removes a saved one.
- `GET /lists/{listId}/posts` accepts `sort`, `limit` (1-50, default 20) and `skip`, and returns `{ items, count, limit, skip }`.
- `PATCH .../position` sets a post's `position`, which is numeric and may be fractional. A client reordering by drag and drop sends only the moved post, with a position between its new neighbours.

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
post is added, removed or reordered. The database seeding script refreshes
`preview` and `newsCount` after loading collections unless run with
`--no-backfill`. Lists written directly to MongoDB do not get this refresh;
use the API for list changes so the stored metadata stays current. Because
`preview` is stored, the stats inside it are a snapshot taken when the list
last changed.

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

Follow relationships are resolved against the users collection. Targets that
are missing or have `isActive: false` are omitted, so `count` is the number of
returned user profiles, not necessarily the number of documents in `follows`.

For avatar bars and filters that only need identity, use the compact variant:

```http
GET /api/v1/users/following
Authorization: Bearer ACCESS_JWT
```

It returns `{ "items": [{ "id", "handle", "displayName", "avatarUrl" }], "count": N }`
for the same users, without stats, bio, cover or tags. `handle` is returned
without a leading `@`.

`GET /api/v1/users/{userId}/lists` accepts a backend user id or handle and
returns `{ items, count }` for that user's public lists only. Private lists are
never included in this profile list.

`GET /api/v1/users/{userId}` returns `stats.forumMemberships` as stored in the
user document. Like the other `stats` values (`followers`, `following`, `posts`)
it is a synthetic figure written by the user generator, not derived from the
`forum_memberships` collection. `stats.posts` is the total number of published
posts (news and opinions together), matching the "Posts" label in the UI.

Older databases may still hold `stats.news` and `stats.highlights`. The
repository no longer ships a migration utility for these fields; re-seed the
`users` collection from current data or use a separately reviewed migration to
map `stats.news` to `stats.posts` and remove the obsolete `stats.highlights`
field.

## 📰 Post Interactions

Post interactions are stored in the `post_interactions` collection.

### Vote

```http
POST /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/vote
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
POST /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/repost
Authorization: Bearer ACCESS_JWT
```

Reposts are idempotent for the same user and post. They increment
`stats.reposts` only when the repost becomes active for the first time.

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
```

List replies for one parent comment:

```http
GET /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/comments/{commentId}/replies?limit=10&cursor=...
```

Both endpoints are public and accept an optional Bearer token. When supplied,
the requester's visibility is checked before returning post and reply content.
They use cursor-based pagination (`limit` `1`–`50`, default `10`).

Both lists are ordered newest first (`createdAt` descending, then `_id`
descending). Each parent comment in the first list embeds a preview of its
replies: `replies` (up to 3, newest first), `repliesLimit`, `repliesCount` (the
total number of replies of the thread, loaded or not), `repliesNextCursor` and
`hasMoreReplies`. Use the `/replies` endpoint with `repliesNextCursor` to load
the rest. Replies are single-level: a reply's `parentComment` is its parent
comment id.

Open one comment thread directly, without paging through the lists, for example
to follow a notification:

```http
GET /api/v1/posts/{scope}/{handleId}/{postType}/{postId}/comments/{commentId}?replyId=...
```

Public, with an optional Bearer token like the other comment endpoints. It
returns the parent comment in the same shape as an item of the comments list.
`replyId` is optional: when it is among the first 50 replies, `replies` holds
every reply from the newest down to it, and `repliesNextCursor` /
`hasMoreReplies` continue after the last one returned. Without `replyId`, or when
the reply is further down, `replies` is the regular 3-reply preview. `commentId`
may also be a reply id: the API then returns its parent thread focused on that
reply. `404` (`Comment not found.`) when the comment does not belong to the post.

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

Every forum response (`GET /forums`, `/forums/discover`, `/forums/{idOrSlug}`
and `/search/forums`) has the same shape: `title`, `routeSlug`, `description`,
`bannerUrl`/`bannerAlt`, `memberCount`, `isMember`, `myRole` (`admin`,
`moderator`, `member` or `null`), `createdAt`, `createdBy` (`{id, handle,
displayName, avatarUrl}` or `null`), `discussionCount`, `tabs`, `rules`,
`bannedHandles` and `members` (`{id, handle, displayName, avatarUrl, role,
memberSince}`).

`members` is a preview of at most `FORUM_MEMBER_PREVIEW_LIMIT` in list,
discovery and search responses and the roster (up to
`FORUM_DETAIL_MEMBER_LIMIT`) in `GET /forums/{idOrSlug}`. Entries are ordered
by role (admin, moderator, member), then membership date. `memberCount` stays
the stored counter and may exceed the returned preview. `myRole` is resolved
from the full roster, so it is present even when the viewer is not in the
preview.

`GET /forums/{forumId}/posts` lists the visible posts published in a forum.
News are visible to anyone entering the forum; forum-only opinions require
membership.

## 🔍 Search

### Search news

```http
GET /api/v1/search/news?q=QUERY&limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

|Field|Value|
|---|---|
|**Query**|`q` (1–200 chars, required)|
|**Pagination**|Cursor-based; `limit` 1–50 (default 20), `cursor` from the previous response|
|**Order**|`publishedAt` descending, then `_id` descending|
|**Matching**|Case-insensitive substring match on the post `text`; only published `news` with `visibility.scope = global`, outside forums (`container.type` is not `forum`), whose author is active|
|**Response**|`{"items": [PostItem], "nextCursor": "..." \| null, "hasMore": bool, "limit": int, "source": "global", "types": ["news"]}`|
|**PostItem**|`{entityType, entityId, publicId, publishedAt, entity, author: {id, displayName, handle, initials, avatarUrl, avatarColor, isVerified} \| null, forum: {id, title, routeSlug, bannerUrl, bannerAlt} \| null}`|
|**Errors**|`401`, `400` invalid cursor, `422` missing `q` or out-of-range `limit`|

`source` is always `"global"` and `types` always `["news"]` because the response reuses the feed envelope.

### Search people

```http
GET /api/v1/search/people?q=QUERY&limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

|Field|Value|
|---|---|
|**Query**|`q` (1–200 chars, required)|
|**Pagination**|Cursor-based; `limit` 1–50 (default 20)|
|**Order**|`reputation` descending (missing counts as 0), then normalized handle ascending|
|**Matching**|Case-insensitive substring match on the handle and on `displayName`|
|**Response**|`{"items": [FeaturedSource], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}`|
|**FeaturedSource**|`{id, handle, displayName, initials, avatarUrl, bio}`|
|**Errors**|`401`, `400` invalid cursor, `422` missing `q` or out-of-range `limit`|

### Search forums

Searches **every** forum (not only joined ones) by title or description.

```http
GET /api/v1/search/forums?q=QUERY&limit=20
Authorization: Bearer ACCESS_JWT
```

|Field|Value|
|---|---|
|**Query**|`q` (1–200 chars, required); `limit` 1–50|
|**Response**|`{"items": [Forum], "count": int}`; each forum has the full forum shape described in **Forums**, including `isMember` and `myRole`|
|**Errors**|`401`, `422` missing `q` or out-of-range `limit`|

## 🔥 Explore and Trends

```http
GET /api/v1/explore/timelines?tabId=for-you&limit=50
GET /api/v1/explore/top-trends?limit=3
GET /api/v1/explore/trends/{trendId}/posts?limit=20
Authorization: Bearer ACCESS_JWT
```

**Trend:** `{_id, tabId, order, topic, description, media, mediaAlt, mentionsCount, mentionsUnit, activityLabel, voices: [FeaturedSource]}`. `voices` only includes handles that resolve to active users.

|Endpoint|Details|
|---|---|
|`explore/timelines`|Query `tabId` (optional, max 64 chars: only the trends of that tab) and `limit` 1–50 (default 50). No cursor. Order: tab, then stored `order`. Response `{"items": [Trend], "limit": int}`.|
|`explore/top-trends`|Query `limit` 1–50 (default 3). No cursor. The most mentioned trends of the `for-you` tab. Same response shape as timelines.|
|`explore/trends/{trendId}/posts`|Query `limit` 1–50 (default 20). `hasMore` is always `false` and `nextCursor` is `null`. Response `{"items": [PostItem], "nextCursor": null, "hasMore": false, "limit": int, "source": "global", "types": ["news"]}`. `404` for an unknown trend.|

Trends do not store their posts yet (they will be AI-generated). Until then,
`GET /explore/trends/{trendId}/posts` returns a selection of published, global
`news` outside forums with an active author, in this order: posts listed in the
trend's optional `postIds` field; posts whose text mentions words (4+ letters,
up to 6) of the trend `topic`; and recent public news, rotated by a hash of the
trend id so each trend shows a different but stable set. When trends get a real
post association, only the selection in `PostService.list_topic_posts` needs to
be replaced.

## 🔔 Notifications

```http
GET /api/v1/notifications?limit=20&cursor=...
Authorization: Bearer ACCESS_JWT
```

|Field|Value|
|---|---|
|**Pagination**|Cursor-based; `limit` 1–50 (default 20)|
|**Order**|`occurredAt` descending (missing dates last), then `_id` descending|
|**Response**|`{"items": [Notification], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}`|
|**Notification**|`{_id, type, eventText, occurredAt, source, actor, post, reply}`|
|**source**|`{kind, postId?, commentId?, replyId?}`|
|**actor**|`FeaturedSource \| null`|
|**post**|`PostItem \| null`; `null` when the post is no longer visible|
|**reply**|`{id, text, createdAt, author: FeaturedSource \| null} \| null`|
|**Errors**|`401`, `400` invalid cursor, `422` out-of-range `limit`|

Notifications are read-only: they come from the seeded `notifications` collection.

## 🕘 History

One record per `(userId, postId)`; revisiting a post updates `viewedAt`.

```http
POST   /api/v1/history
GET    /api/v1/history?limit=20&cursor=...
DELETE /api/v1/history/{postId}
DELETE /api/v1/history
Authorization: Bearer ACCESS_JWT
```

|Field|Value|
|---|---|
|**Stored schema**|`{_id, userId, postId, viewedAt}`|
|**POST body**|`{postId: str}` (1–64 chars); response `200` `{"postId": str, "viewedAt": ISO-8601}`|
|**GET**|Cursor-based; `limit` 1–50 (default 20); order `viewedAt` descending, then `_id` descending|
|**GET response**|`{"items": [HistoryItem], "nextCursor": "..." \| null, "hasMore": bool, "limit": int}`|
|**HistoryItem**|`{_id, postId, viewedAt, post: PostItem \| null}`; `post` is `null` (no error) if the post is no longer visible|
|**DELETE {postId}**|Removes that entry for the authenticated user (idempotent, `204`)|
|**DELETE (no postId)**|Removes all entries for the authenticated user (`204`)|
|**Errors**|`401`; `404` on POST when the post is not found or not visible (no entry is created); `400` invalid cursor; `422` invalid body or out-of-range `limit`|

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

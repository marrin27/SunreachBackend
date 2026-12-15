# Data Model

## Users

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
  "handle": "AgendaCultural",
  "handleNormalized": "agendacultural",
  "email": "agendacultural@news-social.local",
  "emailNormalized": "agendacultural@news-social.local",
  "passwordHash": "$argon2id$...",
  "isActive": true
}
```

## Refresh Tokens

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

## List Documents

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

## Posts

Post documents use string `_id` values. Key fields:

```txt
_id
type             (news | opinion)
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

## Follows

```txt
_id
followerId
followedId
createdAt
```

The `follows` collection uses `followerId`/`followedId` field names consistently
across backend, seed, and frontend. There is no `status` field: every stored
relationship edge is active. User-facing followed-user lists resolve each
`followedId` against `users` and omit missing or `isActive: false` profiles, so
the number of returned users can be lower than the number of follow documents.
The repository no longer includes a migration script for legacy documents
carrying `status`; normalize or re-seed those documents through a separately
reviewed data migration if needed.

## Forum Memberships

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

## Forums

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

The API exposes every one of these fields: `createdByUserId` becomes `createdBy`
(a user summary), `bannedProfiles` becomes `bannedHandles`, and the active
`forum_memberships` of each forum become `members` (with their `role`) and the
viewer's `myRole`.

## Trends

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

## Media

The `url` returned by the media endpoints is not stored: the backend resolves it on every read with the active storage driver.

```txt
id
object_key
original_filename
content_type
size_bytes
sha256
status          (ready | deleted)
created_at
created_by      (absent on the shared seed assets)
```

## Post Interactions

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

## Post Comments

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

## Saved Lists

```txt
_id
userId
listId
savedAt
```

## List Posts

```txt
_id
listId
postId
addedAt
position
```

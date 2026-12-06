# Collections Data Guide

The `collections/` directory contains the canonical Mongo-style JSON datasets of Sunreach. The directory and this guide are **identical in the backend and the frontend repositories**: keep both copies in sync when collections are regenerated.

- **Backend:** `scripts/seed_database.py` imports the files into MongoDB.
- **Frontend:** the application never reads these files. UI code must not import collection JSON; it only sees the data through the backend API. The directory is kept here so the example data and its generators travel with both repositories.

This directory is data, not application documentation. General project documentation lives under `docs/`.

## How It Works

```text
generators  ->  collections/*.json  ->  seed_database.py  ->  MongoDB  ->  backend API  ->  frontend
```

- `collections/` stores canonical documents and relationships.
- The filename is the collection name (`users.json` becomes the `users` collection).
- The backend seed script imports the files in dependency order.

## Files

| File | Documents | Notes |
| --- | ---: | --- |
| `users.json` | 60 | User profiles and identity, with `passwordHash` (example data). |
| `credentials.json` | 60 | Example login credentials (development only). |
| `user_settings.json` | 60 | Per-user settings (`userId`). |
| `forums.json` | 18 | Forum entities. |
| `forum_memberships.json` | 128 | Memberships (`forumId`, `userId`, `role`, `status`). |
| `posts.json` | 49 | 35 news + 14 opinion posts. Forum posts are authored by active members. |
| `post_comments.json` | 70 | Post comments and replies. |
| `post_interactions.json` | 80 | Votes and reposts per post and user. |
| `user_lists.json` | 12 | User-created lists (`createdByUserId`, `name`, `visibility`, `defaultSort`). |
| `list_posts.json` | 36 | Items in lists (`listId`, `postId`, `addedByUserId`, `position`, `addedAt`). |
| `saved_lists.json` | 171 | Lists saved by users (`userId`, `listId`, `savedAt`). |
| `follows.json` | 162 | Follow relationships (`followerId`, `followedId`, `createdAt`). |
| `notifications.json` | 30 | User notifications. |
| `trends.json` | 35 | Explore and trending topics. |
| `reports.json` | 15 | User and content reports. |

Document counts reflect the checked-in files; update them when collections are regenerated.

## Generation

Generators are the only way these files are produced; there is no post-processing step. They read the collections they depend on through a strict JSON reader that accepts BOM, CRLF and UTF-16 files and **fails loudly**: no silent fallbacks and no invented ids.

Both toolchains implement the same generators:

| Toolchain | Location | Run as |
| --- | --- | --- |
| Node.js | `scripts/` in the frontend repository (`generate-*.js`) | `node generate-users.js ...` from the folder with the scripts |
| Python | `scripts/data_generators/` in the backend repository (`generate_*.py`) | `python scripts\data_generators\generate_users.py ...` from the backend root |

The deterministic generators (`follows`, `user_lists`, `list_posts`, `saved_lists`) give byte-identical output in both toolchains for the same input. The random ones (users, forums, posts, ...) have the same fields, ids and rules, but different random values. The backend adds a `SEED` environment variable to repeat a run.

Run them in this order (names without extension; `-` in Node, `_` in Python):

```text
generate-users             -> users.json (+ media.json, the fixed media pool)
generate-forums            -> forums.json                (needs users)
generate-forum-memberships -> forum_memberships.json     (needs forums, users)
generate-posts             -> posts.json                 (needs users, forums, memberships)
generate-comments          -> post_comments.json         (needs posts, users)
generate-post-interactions -> post_interactions.json     (needs posts, users)
generate-user-lists        -> user_lists.json            (needs users)
generate-list-posts        -> list_posts.json            (needs user_lists, posts)
generate-saved-lists       -> saved_lists.json           (needs user_lists, users)
generate-follows           -> follows.json               (needs users)
generate-user-settings     -> user_settings.json         (needs users)
generate-reports           -> reports.json               (needs posts, users)
generate-trends            -> trends.json                (needs users)
generate-notifications     -> notifications.json         (needs posts, users, post_comments, forum_memberships)
```

Every script documents its arguments in its header. The Python port also has `generate_opinions.py`, an optional extra that creates more opinion posts.

After regenerating, check the references between collections and fix every reported problem before importing:

```text
node validate-collections.js <collections-dir>                        (frontend repository)
python scripts\check_collections_integrity.py                         (backend repository, reads ./collections)
```

Both verify that post authors, user containers, forum containers, comments, follows and memberships reference existing documents. Exit code `1` means problems were found.

Rules the generators guarantee:

- A post whose `container.type` is `forum` belongs to that forum only: it is never listed on the author's public profile, the global feed or news search.
- Posts inside a forum are authored by an active member of that forum. About 30% of posts are `opinion` posts (followers scope on a user timeline, forum scope inside a forum).
- Trend `voices` are real user handles (the most-followed active users), never invented names.
- All images and videos (users, forums, posts, trends) are assets of the fixed media pool and use backend media URLs (`{PUBLIC_BASE_URL}/simulated-media/...`). Only link-preview targets are external `.example` URLs.
- Every user shares the same example password (`DevPassword123!`), hashed with Argon2id. The password, the `@news-social.local` emails and the hashes are fictional development data.

## Media

`media.json` is the `media` collection: `id`, `object_key`, `original_filename`, `content_type`, `size_bytes`, `sha256`, `status`, `created_at` (no `_id`, no `url`: the backend resolves the URL on every read). Posts, users, forums and trends reference its 10 fixed assets (7 images and 3 videos); the generators write it on every run.

The asset files must also exist in the backend media directory, `MEDIA_FILES_DIR`. The Node generators default to `../../backend/.dev-media`; the Python generators default to `.dev-media` in the backend root. The generators write the placeholder PNGs; the 3 videos (`videos/seed/seed-video-{1..3}.mp4`) must be added by hand.

## Known Limitations

- `users.stats` (`following`, `followers`, `posts`, `forumMemberships`) is a synthetic figure, not derived from follows, posts or memberships; likewise `posts.stats`. `stats.posts` is the total number of published posts (news and opinions).
- Regenerating any collection gives new random `_id`s: regenerate and re-import the dependent collections together.
- Argon2 salts are random, so `passwordHash` values change on every run, even with `SEED`.

# Seeding and Data Scripts

The repository ships example collections under `collections/`, the generators that produce them, and the scripts that load and maintain them. The `collections/` folder and the generators exist in both the backend and the frontend repositories.

## Data generators

The example collections are produced by the Python scripts
in `scripts/data_generators/`; nothing in the seed is written by hand. The same
generators also exist as Node scripts in the frontend repository and produce
the same collections (the deterministic ones are byte-identical).

Install the extra dependency once (`argon2-cffi` is only needed by
`generate_users.py` and `hash_generator/`):

```powershell
pip install -r requirements.txt
```

Run them from the repository root, **in this order**, because each generator
reads the files produced by the previous ones and aborts instead of inventing
ids:

```powershell
python scripts\data_generators\generate_users.py 60 > collections\users.json
python scripts\data_generators\generate_forums.py 25 collections\users.json > collections\forums.json
python scripts\data_generators\generate_forum_memberships.py 20 collections\forums.json collections\users.json > collections\forum_memberships.json
python scripts\data_generators\generate_posts.py 40 collections\users.json collections\forums.json collections\forum_memberships.json > collections\posts.json
python scripts\data_generators\generate_opinions.py 10 collections\users.json collections\forums.json collections\forum_memberships.json > collections\opinions.json
python scripts\data_generators\generate_comments.py 60 collections\posts.json collections\users.json > collections\post_comments.json
python scripts\data_generators\generate_post_interactions.py 80 collections\posts.json collections\users.json > collections\post_interactions.json
python scripts\data_generators\generate_user_lists.py 12 collections\users.json > collections\user_lists.json
python scripts\data_generators\generate_list_posts.py 6 collections\user_lists.json collections\posts.json > collections\list_posts.json
python scripts\data_generators\generate_saved_lists.py 8 collections\user_lists.json collections\users.json > collections\saved_lists.json
python scripts\data_generators\generate_follows.py collections\users.json > collections\follows.json
python scripts\data_generators\generate_user_settings.py collections\users.json > collections\user_settings.json
python scripts\data_generators\generate_reports.py 10 collections\posts.json collections\users.json > collections\reports.json
python scripts\data_generators\generate_trends.py collections\users.json > collections\trends.json
python scripts\data_generators\generate_notifications.py 30 collections\posts.json collections\users.json collections\post_comments.json collections\forum_memberships.json > collections\notifications.json
python scripts\check_collections_integrity.py
```

`generate_posts.py` already produces both news and opinion posts (about 30%
are opinions). `generate_opinions.py` is an optional extra that creates more
opinion posts (follower-only and forum opinions) for the same `posts`
collection. Every script documents its arguments in its module docstring.

Notes:

- **Passwords.** `generate_users.py` hashes one shared development password
  (`DevPassword123!`) with Argon2id, so any generated user can log in. Pass a
  different password as the second argument, or `--per-user` to get one random
  password per account (credentials are printed on stderr). These are example
  data only; never reuse them outside local development.
- **Media.** Images and videos come from a fixed pool of 10 assets recorded in
  `media.json`. The placeholder PNGs are written under `MEDIA_FILES_DIR`
  (default `.dev-media/`); the three videos
  (`videos/seed/seed-video-{1..3}.mp4`) must be added by hand, and the script
  lists the ones that are missing.
- **Reproducibility.** The deterministic generators (`follows`, `user_lists`,
  `list_posts`, `saved_lists`) always give the same output for the same input.
  For the random ones, set `SEED` (for example `$env:SEED = "42"`) to repeat a
  run; Argon2 salts stay random, so `passwordHash` values still change.
- **Environment variables.** `PUBLIC_BASE_URL` (default `http://localhost:8000`),
  `LOCAL_MEDIA_ROUTE` (default `/simulated-media`), `MEDIA_JSON` (default
  `media.json`), `MEDIA_FILES_DIR` and `MEDIA_EXTENDED_JSON=1` (writes dates as
  `{"$date": ...}`).
- **Helpers.** `jsutil.py` and `jsfaker.py` deliberately reproduce a few
  JavaScript semantics (rounding, truthiness, `parseInt`) so the Python output
  matches the Node generators. They replace the `faker` package, which is not
  required.
- **Tests.** `tests/scripts/test_list_collections_determinism.py` builds a small
  dataset in a temporary folder and checks the generators are deterministic.

## Loading the data into MongoDB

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

## Maintenance scripts

| Script | Purpose |
| -------- | --------- |
| `scripts\check_collections_integrity.py` | Checks referential integrity over `collections/*.json` (exit code 1 on unresolved references). |
| `scripts\backfill_list_previews.py` | Rebuilds `preview` and `newsCount` on lists written directly to MongoDB. |
| `scripts\backfill_news_reputation_scores.py` | Recomputes news reputation scores. |
| `scripts\migrate_user_stats.py [--dry-run]` | Renames `stats.news` to `stats.posts` and drops `stats.highlights` on existing users (idempotent). |
| `scripts\migrate_follows_schema.py` | Migrates legacy `follows` documents that carry `status`. |

`stats.posts` is the total number of published posts (news and opinions); like the other `stats` values it is a synthetic figure written by the user generator.

## Password hash utility

`scripts\hash_generator\generate_password_hash.py` creates and verifies Argon2id hashes with the same parameters as the backend:

```powershell
python scripts\hash_generator\generate_password_hash.py "DevPassword123!"
python scripts\hash_generator\generate_password_hash.py "DevPassword123!" --verify '$argon2id$...'
```

It also has a batch mode (`--batch`) and a mode that patches the `passwordHash` of every record in a users file (`--patch-seed`); the options are documented in the script's module docstring. Do not store plain-text passwords in MongoDB or seed files.

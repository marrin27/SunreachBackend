# Seeding and Data Scripts

The repository ships example collections under `collections/`, the generators that produce them, and the scripts that load and maintain them. A corresponding collection/generator set is also maintained in the frontend repository; this guide describes the backend workflow.

## Using the example data (optional)

The example collections are a ready-made starting point so you do not have to
run the generators from scratch. Neither the API nor the frontend requires
them: you can seed your own data instead (generated with these scripts and
other arguments, imported, or created by hand), as long as it follows
[DATA_MODEL.md](DATA_MODEL.md). Each developer can keep a different dataset.
`seed_database.py` clears and reloads the collections it supports, so do not
run it against a database whose data you want to keep.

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
ids. Set `MEDIA_JSON` so the media registry writes its output into the
directory consumed by the seed script:

```powershell
$env:MEDIA_JSON = "collections\media.json"
python scripts\data_generators\generate_users.py 60 > collections\users.json
python scripts\data_generators\generate_forums.py 25 collections\users.json > collections\forums.json
python scripts\data_generators\generate_forum_memberships.py 20 collections\forums.json collections\users.json > collections\forum_memberships.json
python scripts\data_generators\generate_posts.py 40 collections\users.json collections\forums.json collections\forum_memberships.json > collections\posts.json
```

`generate_posts.py` already produces both news and opinion posts (about 30%
are opinions). `generate_opinions.py` is an optional extra that emits only
additional opinion documents; it does not append them to `posts.json`.
`seed_database.py` does not load an `opinions` collection, so merge any extra
output into `collections\posts.json` now, before continuing with the dependent
generators below. The following PowerShell sequence writes the extra records
to a temporary file and appends them to the existing post array:

```powershell
$extraOpinions = Join-Path $env:TEMP "sunreach-extra-opinions.json"
python scripts\data_generators\generate_opinions.py 10 collections\users.json collections\forums.json collections\forum_memberships.json > $extraOpinions
@'
import json
import os
from pathlib import Path

posts_path = Path("collections/posts.json")
extra_path = Path(os.environ["TEMP"]) / "sunreach-extra-opinions.json"
posts = json.loads(posts_path.read_text(encoding="utf-8"))
extra = json.loads(extra_path.read_text(encoding="utf-8"))
posts_path.write_text(
    json.dumps(posts + extra, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
'@ | python -
Remove-Item $extraOpinions
```

Do not redirect the opinion generator directly to `posts.json`, which would
replace existing posts, or leave its output as `opinions.json` and expect the
seed script to import it.

Continue the generation sequence:

```powershell
python scripts\data_generators\generate_comments.py 60 collections\posts.json collections\users.json > collections\post_comments.json
python scripts\data_generators\generate_post_interactions.py 80 collections\posts.json collections\users.json > collections\post_interactions.json
python scripts\data_generators\generate_user_lists.py 12 collections\users.json > collections\user_lists.json
python scripts\data_generators\generate_list_posts.py 6 collections\user_lists.json collections\posts.json > collections\list_posts.json
python scripts\data_generators\generate_saved_lists.py 8 collections\user_lists.json collections\users.json > collections\saved_lists.json
python scripts\data_generators\generate_follows.py collections\users.json > collections\follows.json
python scripts\data_generators\generate_user_settings.py collections\users.json > collections\user_settings.json
python scripts\data_generators\generate_reports.py 10 collections\posts.json collections\users.json > collections\reports.json
python scripts\data_generators\generate_trends.py collections\users.json > collections\trends.json
python scripts\data_generators\generate_notifications.py 30 collections\posts.json collections\users.json collections\post_comments.json collections\forum_memberships.json collections\follows.json collections\user_lists.json collections\list_posts.json collections\saved_lists.json > collections\notifications.json
```

Every script documents its arguments in its module docstring.

After generation (and any optional merge), validate the collection references:

```powershell
python scripts\check_collections_integrity.py
```

Notes:

- **Passwords.** `generate_users.py` hashes one shared development password
  (`DevPassword123!`) with Argon2id, so any generated user can log in. Pass a
  different password as the second argument, or `--per-user` to get one random
  password per account (credentials are printed on stderr). These are example
  data only; never reuse them outside local development. The hashes are
  self-contained (algorithm, parameters and salt are stored in the hash) and do
  not depend on `JWT_SECRET_KEY` or any other `.env` value, so the seeded users
  can log in on any machine with the example password. No `credentials.json`
  is generated: the only password is the one above.
- **Media.** Images and videos come from a fixed pool of 10 assets recorded in
  `media.json`, which also lists the sandbox assets owned by two generated users. The placeholder PNGs are written under `MEDIA_FILES_DIR`
  (default `.dev-media/`); the three videos
  (`videos/seed/seed-video-{1..3}.mp4`) are not distributed (see
  [Test videos](#test-videos)), and the script lists the ones that are missing.
- **Reproducibility.** The deterministic generators (`follows`, `user_lists`,
  `list_posts`, `saved_lists`) always give the same output for the same input.
  For the random ones, set `SEED` (for example `$env:SEED = "42"`) to repeat a
  run (each generator derives its own random stream from `SEED` and its script
  name, so two generators never repeat ids); Argon2 salts stay random, so `passwordHash` values still change.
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

## Test videos

The repository does not include the three seed videos. With
[ffmpeg](https://ffmpeg.org/) in your `PATH`, generate synthetic ones with
audio:

```powershell
python scripts\generate_test_videos.py
```

They are written under `MEDIA_FILES_DIR` (default `.dev-media/`) and existing
files are never overwritten. You can instead add your own videos with audio as
`videos/seed/seed-video-{1..3}.mp4`; you are responsible for their license.

## Loading the data into MongoDB

The `seed_database.py` script imports supported collection files from JSON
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

Each supported collection file is either a top-level JSON array of documents
or an object with an array value (e.g. `{"users": [...]}`).
The filename determines the collection name (e.g. `users.json` → `users`
collection). Only names in the script's `SEED_ORDER` are processed. Missing
supported files are reported and skipped; extra JSON files (including
`reports.json` and `user_settings.json`) are not imported.

Insertion order (dependency-respecting):

1. `forums`
2. `users`
3. `follows`
4. `forum_memberships`
5. `posts`
6. `media`
7. `post_interactions`
8. `post_comments`
9. `trends`
10. `notifications`
11. `user_lists`
12. `saved_lists`
13. `list_posts`

After seeding, the script backfills `preview` and `newsCount` on every list so
their stored metadata matches the current contents. Collections not present in
the directory are skipped with a message.

## Maintenance scripts

| Script | Purpose |
| -------- | --------- |
| `scripts\check_collections_integrity.py` | Checks referential integrity over `collections/*.json` (exit code 1 on unresolved references). |

The repository no longer includes migration scripts for legacy follow fields
or user-stat fields. Re-seed those collections from current data, or use a
separately reviewed migration when existing database records must be preserved.

`stats.posts` is the total number of published posts (news and opinions); like the other `stats` values it is a synthetic figure written by the user generator.

## Password hash utility

`scripts\hash_generator\generate_password_hash.py` creates and verifies Argon2id hashes with the same parameters as the backend:

```powershell
python scripts\hash_generator\generate_password_hash.py "DevPassword123!"
python scripts\hash_generator\generate_password_hash.py "DevPassword123!" --verify '$argon2id$...'
```

It also has a batch mode (`--batch`) and a mode that patches the `passwordHash` of every record in a users file (`--patch-seed`); the options are documented in the script's module docstring. A credentials file is written only when `--credentials-output` is given. Do not store plain-text passwords in MongoDB or seed files.

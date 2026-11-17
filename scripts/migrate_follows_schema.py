#!/usr/bin/env python3
"""Migrate legacy relationship documents to the current schema.

Current schema (canonical, seeded from collections/):

- `follows`: fields `_id`, `followerId`, `followedId`, `createdAt`. No `status`.
  Unique index `uniq_follows_follower_followed` on `(followerId, followedId)`.
- `forum_memberships`: fields `_id`, `userId`, `forumId`, `memberSince`, `role`,
  `status`. Index `idx_forum_memberships_user_status_forum` on
  `(userId, status, forumId)`.

This script is **safe to run against any MongoDB** and is idempotent:

1. Drops the legacy `follows` index `idx_follows_follower_status_following`
   (created by an older version of the startup routine).
2. Renames `forum_memberships` fields `profile` -> `userId` and `forum` ->
   `forumId` on documents that still carry the legacy names.
3. Drops the legacy `forum_memberships` index
   `idx_forum_memberships_profile_status_forum`.

4. Renames legacy `follows` fields (`follower`/`following`/`followingId` ->
   `followerId`/`followedId`) and removes the retired `status` field, so the
   unique index on `(followerId, followedId)` can be built at startup.
5. Warns when duplicate `(followerId, followedId)` pairs remain, because they
   would make that unique index fail. Duplicates are reported, never deleted.

Documents already in the current schema are left untouched.

Usage:
    python scripts/migrate_follows_schema.py [--dry-run]

Environment:
    MONGO_URI and MONGO_DB_NAME are read from the same Settings used by the
    rest of the backend, so a normal `.env` works.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from pymongo import AsyncMongoClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings  # noqa: E402

LEGACY_FOLLOW_INDEX = "idx_follows_follower_status_following"
LEGACY_MEMBERSHIP_INDEX = "idx_forum_memberships_profile_status_forum"


async def migrate(db, dry_run: bool) -> dict[str, int]:
    """Drop legacy indexes and rename legacy forum_memberships fields."""
    settings = get_settings()
    follows = db[settings.mongo_follows_collection]
    memberships = db[settings.mongo_forum_memberships_collection]

    report: dict[str, int] = {
        "follows_fields_renamed": 0,
        "follows_status_removed": 0,
        "follows_duplicate_pairs": 0,
        "follows_legacy_index_dropped": 0,
        "forum_memberships_legacy_index_dropped": 0,
        "forum_memberships_profile_renamed": 0,
        "forum_memberships_forum_renamed": 0,
    }

    # 0. Rename legacy follows fields and remove `status` (idempotent).
    for legacy_field, new_field in (
        ("follower", "followerId"),
        ("following", "followedId"),
        ("followingId", "followedId"),
    ):
        query = {legacy_field: {"$exists": True}}
        if dry_run:
            count = await follows.count_documents(query)
            print(f"[dry-run] would rename {legacy_field} -> {new_field} on {count} follows document(s)")
            report["follows_fields_renamed"] += count
            continue

        result = await follows.update_many(
            query,
            [
                {"$set": {new_field: {"$ifNull": [f"${new_field}", f"${legacy_field}"]}}},
                {"$unset": legacy_field},
            ],
        )
        print(f"[migrate] renamed {legacy_field} -> {new_field} on {result.modified_count} follows document(s)")
        report["follows_fields_renamed"] += result.modified_count

    if dry_run:
        count = await follows.count_documents({"status": {"$exists": True}})
        print(f"[dry-run] would remove status from {count} follows document(s)")
        report["follows_status_removed"] = count
    else:
        result = await follows.update_many({"status": {"$exists": True}}, {"$unset": {"status": ""}})
        print(f"[migrate] removed status from {result.modified_count} follows document(s)")
        report["follows_status_removed"] = result.modified_count

    duplicates_cursor = await follows.aggregate(
        [
            {
                "$group": {
                    "_id": {
                        "f": {"$ifNull": ["$followerId", "$follower"]},
                        "t": {"$ifNull": ["$followedId", {"$ifNull": ["$followingId", "$following"]}]},
                    },
                    "n": {"$sum": 1},
                }
            },
            {"$match": {"n": {"$gt": 1}}},
            {"$count": "pairs"},
        ]
    )
    duplicates = await duplicates_cursor.to_list(length=1)
    report["follows_duplicate_pairs"] = duplicates[0]["pairs"] if duplicates else 0
    if report["follows_duplicate_pairs"]:
        print(
            f"[migrate] WARNING: {report['follows_duplicate_pairs']} duplicate "
            "(followerId, followedId) pair(s) found; the unique index "
            "uniq_follows_follower_followed cannot be built until they are removed."
        )

    # 1. Drop legacy follows index (idempotent: missing indexes are ignored).
    try:
        if dry_run:
            print(f"[dry-run] would drop index {LEGACY_FOLLOW_INDEX!r} on follows")
            report["follows_legacy_index_dropped"] = 1
        else:
            await follows.drop_index(LEGACY_FOLLOW_INDEX)
            print(f"[migrate] dropped legacy index {LEGACY_FOLLOW_INDEX!r} on follows")
            report["follows_legacy_index_dropped"] = 1
    except Exception as exc:  # noqa: BLE001 - index may already be gone
        print(f"[migrate] index {LEGACY_FOLLOW_INDEX!r} not present ({exc})")

    # 2. Rename legacy forum_memberships fields (idempotent).
    for legacy_field, new_field, key in (
        ("profile", "userId", "profile"),
        ("forum", "forumId", "forum"),
    ):
        query = {legacy_field: {"$exists": True}}
        if dry_run:
            count = await memberships.count_documents(query)
            print(f"[dry-run] would rename {legacy_field} -> {new_field} on {count} forum_memberships document(s)")
            report[f"forum_memberships_{key}_renamed"] = count
            continue

        result = await memberships.update_many(
            query,
            [
                {"$set": {new_field: f"${legacy_field}"}},
                {"$unset": legacy_field},
            ],
        )
        print(f"[migrate] renamed {legacy_field} -> {new_field} on {result.modified_count} forum_memberships document(s)")
        report[f"forum_memberships_{key}_renamed"] = result.modified_count

    # 3. Drop legacy forum_memberships index.
    try:
        if dry_run:
            print(f"[dry-run] would drop index {LEGACY_MEMBERSHIP_INDEX!r} on forum_memberships")
            report["forum_memberships_legacy_index_dropped"] = 1
        else:
            await memberships.drop_index(LEGACY_MEMBERSHIP_INDEX)
            print(f"[migrate] dropped legacy index {LEGACY_MEMBERSHIP_INDEX!r} on forum_memberships")
            report["forum_memberships_legacy_index_dropped"] = 1
    except Exception as exc:  # noqa: BLE001 - index may already be gone
        print(f"[migrate] index {LEGACY_MEMBERSHIP_INDEX!r} not present ({exc})")

    return report


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true",
                        help="Print planned changes without writing to MongoDB.")
    args = parser.parse_args()

    settings = get_settings()
    print(f"[migrate] target: {settings.mongo_uri}/{settings.mongo_db_name}")

    client = AsyncMongoClient(settings.mongo_uri)

    try:
        await client.admin.command("ping")
        db = client[settings.mongo_db_name]
        report = await migrate(db, dry_run=args.dry_run)
        print(f"[migrate] report: {report}")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
"""Migrate stored user documents to the current `stats` shape.

- `stats.news` is renamed to `stats.posts` (total posts: news and opinions).
- `stats.highlights` (an unused counter) is removed.

The script is idempotent: running it again changes nothing. Use it on databases
created before this change, or re-run the seed with regenerated collections
instead.

Usage (from the backend root):
    python scripts/migrate_user_stats.py [--dry-run]
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import AsyncMongoClient

from app.core.config import get_settings


async def migrate(dry_run: bool) -> None:
    """Rename `stats.news` to `stats.posts` and drop `stats.highlights`."""
    settings = get_settings()
    client = AsyncMongoClient(settings.mongo_uri)

    try:
        users = client[settings.mongo_db_name][settings.mongo_users_collection]
        pending = await users.count_documents(
            {"$or": [{"stats.news": {"$exists": True}}, {"stats.highlights": {"$exists": True}}]}
        )
        print(f"Users to migrate: {pending}")

        if dry_run or pending == 0:
            return

        result = await users.update_many(
            {},
            {"$rename": {"stats.news": "stats.posts"}, "$unset": {"stats.highlights": ""}},
        )
        print(f"Modified documents: {result.modified_count}")
    finally:
        await client.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Only count affected users.")
    arguments = parser.parse_args()
    asyncio.run(migrate(arguments.dry_run))


if __name__ == "__main__":
    main()

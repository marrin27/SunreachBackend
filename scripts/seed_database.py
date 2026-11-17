#!/usr/bin/env python3
"""Idempotent seed script for the Sunreach backend database.

Imports every collection from JSON files located under `collections/` in the
correct dependency order. Each collection is cleared and re-seeded, so the
script can be run repeatedly without duplicating documents or leaving
orphans. After seeding, it backfills `preview` and `newsCount` on every list so
their stored metadata matches the current contents.

Usage:
    python scripts/seed_database.py [--collections-dir PATH] [--dry-run] [--no-backfill]

The collections directory must contain one JSON file per collection. Each file
is either a top-level JSON array of documents or an object with a single key
holding the array (e.g. {"users": [...]}). The filename determines the
collection name (e.g. users.json -> users collection).

Order of insertion (dependency-respecting):

    1. forums            (no dependencies)
    2. users             (no dependencies)
    3. follows           (users)
    4. forum_memberships (users, forums)
    5. posts             (users, forums)
    6. media             (no dependencies)
    7. post_interactions (posts, users)
    8. post_comments     (posts, users)
    9. trends            (users, through `voices` handles)
    10. notifications    (users, posts, post_comments)
    11. lists            (users)
    12. saved_lists      (users, lists)
    13. list_posts       (lists, posts)

Safety:
    This script is intended for local development only. It refuses to run
    against a non-local MongoDB unless --force is passed, and it prints the
    target database and document counts before making any change.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

from pymongo import AsyncMongoClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings  # noqa: E402
from app.database.mongodb import create_mongodb_indexes  # noqa: E402
from app.repositories.lists_repository import ListsRepository  # noqa: E402
from app.repositories.post_repository import PostRepository  # noqa: E402
from app.services.list_service import ListService  # noqa: E402

# Dependency-respecting insertion order. Collections not present in the
# collections directory are silently skipped. The seed files use the
# `user_lists`/`list_posts`/`saved_lists` naming convention, so the order
# below maps to those filenames.
SEED_ORDER: list[str] = [
    "forums",
    "users",
    "follows",
    "forum_memberships",
    "posts",
    "media",
    "post_interactions",
    "post_comments",
    "trends",
    "notifications",
    "user_lists",
    "saved_lists",
    "list_posts",
]

# Hosts that are unambiguously local. Anything else requires --force.
LOCAL_HOSTS = {
    "localhost",
    "127.0.0.1",
    "::1",
    "0.0.0.0",
}


def _host_of(host_port: str) -> str:
    """Return the bare host of a `host[:port]` or `[ipv6]:port` fragment."""
    host_port = host_port.strip()

    if host_port.startswith("["):
        return host_port[1:].split("]", 1)[0].lower()

    if host_port.count(":") == 1:
        return host_port.rsplit(":", 1)[0].lower()

    return host_port.lower()


def is_local_uri(uri: str) -> bool:
    """Return True only when EVERY host in the MongoDB URI is a local host.

    The hosts are parsed from the URI authority instead of searching for
    substrings, so a remote URI that merely mentions "localhost" (for example
    in a query option or a database name) is not treated as local. SRV URIs
    are never local because they resolve through DNS.
    """
    if uri.lower().startswith("mongodb+srv://"):
        return False

    authority = urlsplit(uri).netloc.rsplit("@", 1)[-1]
    hosts = [_host_of(part) for part in authority.split(",") if part.strip()]

    return bool(hosts) and all(host in LOCAL_HOSTS for host in hosts)


def load_documents(path: Path) -> list[dict]:
    """Load a JSON file and return a flat list of document dicts.

    Auto-detects the encoding: tries UTF-8 first, then falls back to
    UTF-16 LE/BE and latin-1 so files written by other tooling (e.g.
    Windows Notepad with a BOM) are handled transparently.
    """
    raw_bytes = path.read_bytes()

    for encoding in ("utf-8-sig", "utf-16", "utf-16-le", "utf-16-be", "latin-1"):
        try:
            raw = json.loads(raw_bytes.decode(encoding))
            break
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    else:
        raise SystemExit(f"Could not decode JSON in {path.name}")

    if isinstance(raw, list):
        return raw

    if isinstance(raw, dict):
        for value in raw.values():
            if isinstance(value, list):
                return value
        raise SystemExit(f"No array found in {path.name}")

    raise SystemExit(f"Unsupported JSON shape in {path.name}")


async def seed_collection(db, collection_name: str, documents: list[dict]) -> int:
    """Clear and re-seed a single collection.

    Uses `delete_many` + `insert_many` so the operation is repeatable: re-running
    the script produces the same final state regardless of prior runs. Documents
    that reference other collections (e.g. posts referencing users) are loaded
    after their dependencies, so referential integrity is preserved.
    """
    collection = db[collection_name]

    await collection.delete_many({})

    if not documents:
        return 0

    result = await collection.insert_many(documents, ordered=False)
    return len(result.inserted_ids)


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--collections-dir", default="collections",
                        help="Directory containing one JSON file per collection (default: collections).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print what would be seeded without writing to MongoDB.")
    parser.add_argument("--no-backfill", action="store_true",
                        help="Skip the list preview/newsCount backfill after seeding.")
    parser.add_argument("--force", action="store_true",
                        help="Allow seeding against a non-local MongoDB (dangerous).")
    args = parser.parse_args()

    settings = get_settings()

    if not args.dry_run and not is_local_uri(settings.mongo_uri):
        if not args.force:
            raise SystemExit(
                f"Refusing to seed against non-local MongoDB: {settings.mongo_uri!r}. "
                "Pass --force to override (this is destructive)."
            )
        print(f"[seed] WARNING: seeding non-local MongoDB: {settings.mongo_uri!r}")

    collections_dir = Path(args.collections_dir)

    if not collections_dir.is_dir():
        raise SystemExit(f"Collections directory not found: {collections_dir}")

    available_files = {p.stem: p for p in collections_dir.glob("*.json")}

    if not available_files:
        raise SystemExit(f"No JSON files found in {collections_dir}")

    client = AsyncMongoClient(settings.mongo_uri)

    try:
        await client.admin.command("ping")
        db = client[settings.mongo_db_name]

        print(f"[seed] target: {settings.mongo_uri}/{settings.mongo_db_name}")
        print(f"[seed] collections dir: {collections_dir}")

        if args.dry_run:
            for collection_name in SEED_ORDER:
                file_path = available_files.get(collection_name)
                if file_path is None:
                    print(f"[seed] skip {collection_name}: no JSON file")
                    continue
                documents = load_documents(file_path)
                print(f"[seed] would seed {collection_name}: {len(documents)} document(s) from {file_path.name}")
            print("\n[seed] Dry run — no documents were written.")
            return

        total_inserted = 0
        total_before = 0

        for collection_name in SEED_ORDER:
            file_path = available_files.get(collection_name)
            if file_path is None:
                print(f"[seed] skip {collection_name}: no JSON file")
                continue

            documents = load_documents(file_path)
            before = await db[collection_name].count_documents({})
            total_before += before
            print(f"[seed] {collection_name}: {len(documents)} document(s) from {file_path.name} "
                  f"(currently {before} in MongoDB)")

            inserted = await seed_collection(db, collection_name, documents)
            total_inserted += inserted
            print(f"[seed]   cleared and inserted {inserted} document(s)")

        print(f"\n[seed] Total inserted: {total_inserted} (cleared {total_before} pre-existing documents)")

        # Recreate indexes using the same startup routine so the seeded state
        # matches what the running app would create on boot.
        print("[seed] recreating indexes via create_mongodb_indexes ...")
        await create_mongodb_indexes(db)
        print("[seed] indexes recreated.")

        if not args.no_backfill:
            print("[seed] Backfilling list previews and newsCount...")
            service = ListService(
                lists_repository=ListsRepository(
                    lists_collection=db[settings.mongo_user_lists_collection],
                    saved_lists_collection=db[settings.mongo_saved_lists_collection],
                    list_posts_collection=db[settings.mongo_list_posts_collection],
                ),
                post_repository=PostRepository(
                    posts_collection=db[settings.mongo_posts_collection],
                    users_collection=db[settings.mongo_users_collection],
                    forums_collection=db[settings.mongo_forums_collection],
                ),
            )
            refreshed = await service.refresh_all_list_previews()
            print(f"[seed] Refreshed preview and newsCount for {refreshed} lists.")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
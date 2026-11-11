#!/usr/bin/env python3
"""Rebuild stored list preview and newsCount fields from their attached posts."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from pymongo import AsyncMongoClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import get_settings  # noqa: E402
from app.repositories.lists_repository import ListsRepository  # noqa: E402
from app.repositories.post_repository import PostRepository  # noqa: E402
from app.services.list_service import ListService  # noqa: E402


async def main() -> None:
    settings = get_settings()
    client = AsyncMongoClient(settings.mongo_uri)

    try:
        await client.admin.command("ping")
        db = client[settings.mongo_db_name]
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
        print(f"Refreshed preview and newsCount for {refreshed} lists.")
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())

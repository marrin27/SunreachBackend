from __future__ import annotations

"""MongoDB connection helpers and automatic index creation."""

from typing import Any

from fastapi import FastAPI
from pymongo import ASCENDING, AsyncMongoClient

from app.core.config import get_settings


settings = get_settings()


def _get_required_setting(name: str) -> str:
    """Retrieve a required setting and raise a clear runtime error if missing."""
    value = getattr(settings, name, None)

    if value is None or str(value).strip() == "":
        raise RuntimeError(f"The configuration variable {name} is not defined.")

    return str(value)


def get_users_collection_name() -> str:
    """Return the configured MongoDB collection name for users."""
    return str(getattr(settings, "MONGO_USERS_COLLECTION", "users"))


async def connect_mongodb(app: FastAPI) -> None:
    """Create an async MongoDB client and connect it to the FastAPI app state."""
    mongo_uri = _get_required_setting("MONGO_URI")
    mongo_db_name = _get_required_setting("MONGO_DB_NAME")

    client = AsyncMongoClient(mongo_uri)

    try:
        await client.admin.command("ping")

        db = client[mongo_db_name]

        app.state.mongo_client = client
        app.state.mongo_db = db

        await create_mongodb_indexes(db)
    except Exception:
        await client.close()
        raise


async def close_mongodb(app: FastAPI) -> None:
    """Close the MongoDB client connection stored in the app state."""
    client = getattr(app.state, "mongo_client", None)

    if client is not None:
        await client.close()

    app.state.mongo_client = None
    app.state.mongo_db = None


async def ping_mongodb(app: FastAPI) -> None:
    """Execute a ping against MongoDB to verify connectivity."""
    client = getattr(app.state, "mongo_client", None)

    if client is None:
        raise RuntimeError("MongoDB is not initialized.")

    await client.admin.command("ping")


async def create_mongodb_indexes(db: Any) -> None:
    """Ensure required MongoDB indexes exist for the users collection."""
    users_collection = db[get_users_collection_name()]

    await users_collection.create_index(
        [("emailNormalized", ASCENDING)],
        unique=True,
        name="uniq_users_email_normalized",
        partialFilterExpression={"emailNormalized": {"$type": "string"}},
    )

    await users_collection.create_index(
        [("handleNormalized", ASCENDING)],
        unique=True,
        name="uniq_users_handle_normalized",
        partialFilterExpression={"handleNormalized": {"$type": "string"}},
    )

    await users_collection.create_index(
        [("isActive", ASCENDING)],
        name="idx_users_is_active",
    )
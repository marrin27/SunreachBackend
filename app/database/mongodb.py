from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pymongo import ASCENDING, AsyncMongoClient

from app.configuraciones.general_config import get_settings


settings = get_settings()


def _get_required_setting(name: str) -> str:
    value = getattr(settings, name, None)

    if value is None or str(value).strip() == "":
        raise RuntimeError(f"La variable de configuración {name} no está definida.")

    return str(value)


def get_users_collection_name() -> str:
    return str(getattr(settings, "MONGO_USERS_COLLECTION", "users"))


async def connect_mongodb(app: FastAPI) -> None:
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
    client = getattr(app.state, "mongo_client", None)

    if client is not None:
        await client.close()

    app.state.mongo_client = None
    app.state.mongo_db = None


async def ping_mongodb(app: FastAPI) -> None:
    client = getattr(app.state, "mongo_client", None)

    if client is None:
        raise RuntimeError("MongoDB no está inicializado.")

    await client.admin.command("ping")


async def create_mongodb_indexes(db: Any) -> None:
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
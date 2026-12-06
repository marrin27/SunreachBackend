# Architecture

The backend and the [frontend](https://github.com/marrin27/Sunreach) live in separate repositories; the frontend reads all of its data from this API.

Below is a directory-focused architecture overview showing how parts of the backend interact at runtime.

```mermaid
flowchart TD
  subgraph App
    API["api/<br/>(HTTP routes)"]
    DEP["dependencies/<br/>(Dependency providers)"]
    SRV["services/<br/>(Business logic)"]
    REP["repositories/<br/>(Data access)"]
    DB["database/<br/>(MongoDB)"]
    MODELS["models/<br/>(Pydantic models)"]
    MAPPERS["mappers/<br/>(DTO ↔ Model mapping)"]
    MID["middlewares/<br/>(Request middleware)"]
    CORE["core/<br/>(Configuration & security)"]
    UTILS["utils/<br/>(Shared helpers)"]
    MEDIA["services/media_storage.py<br/>(Storage driver)"]
  end

  API --> DEP
  API --> CORE
  API --> MID

  DEP --> SRV

  SRV --> REP
  SRV --> MAPPERS
  SRV --> MEDIA

  MAPPERS --> MODELS
  REP --> DB

  MEDIA --> Storage[(Local / MinIO / S3)]
```

Flow summary: requests hit `api/`, dependency providers in `dependencies/` wire services, `services/` implement business logic and call `repositories/` to persist data to `database/`. `mappers/` and `models/` handle data transformation, while `core/`, `middlewares/`, and `utils/` provide cross-cutting functionality.

---

## 🗂️ Project Structure

```txt
app/
|-- main.py
|-- api/
|   `-- v1/
|       |-- auth.py
|       |-- explore.py
|       |-- featured_sources.py
|       |-- forums.py
|       |-- health.py
|       |-- history.py
|       |-- lists.py
|       |-- media.py
|       |-- notifications.py
|       |-- post.py
|       |-- router.py
|       |-- search.py
|       `-- users.py
|-- core/
|   |-- config.py
|   `-- security.py
|-- database/
|   `-- mongodb.py
|-- dependencies/
|   |-- auth.py
|   |-- mongodb.py
|   `-- services.py
|-- middlewares/
|   |-- IPBlocking/
|   |   `-- anti_abuse.py
|   |-- logs/
|   |   |-- errors.py
|   |   `-- logging.py
|   `-- __init__.py
|-- mappers/
|   |-- post_mapper.py
|   `-- user_mapper.py
|-- models/
|   |-- auth.py
|   |-- list.py
|   |-- media.py
|   |-- post.py
|   |-- post_interaction.py
|   `-- user.py
|-- repositories/
|   |-- lists_repository.py
|   |-- media_repository.py
|   |-- post_comments_repository.py
|   |-- post_interactions_repository.py
|   |-- post_repository.py
|   |-- refresh_tokens_repository.py
|   |-- subscriptions_repository.py
|   `-- users_repository.py
|-- services/
|   |-- auth_service.py
|   |-- firebase.py
|   |-- list_service.py
|   |-- media_service.py
|   |-- media_storage.py
|   |-- news_reputation.py
|   |-- post_interaction_service.py
|   |-- post_service.py
|   |-- rate_limit.py
|   `-- user_service.py
`-- utils/
    |-- normalization.py
    |-- post_cursor.py
    `-- temporal/
        `-- generate_password_hash.py
scripts/
|-- backfill_list_previews.py
|-- backfill_news_reputation_scores.py
|-- check_collections_integrity.py
|-- migrate_user_stats.py
|-- seed_database.py
|-- data_generators/
|   |-- generate_*.py        (one generator per collection)
|   |-- json_io.py, media_registry.py, migrate_media.py
|   `-- jsutil.py, jsfaker.py (shared helpers)
`-- hash_generator/
    |-- password_hash.py
    `-- generate_password_hash.py
tests/
`-- scripts/
    `-- test_list_collections_determinism.py
```

Seeding and generator scripts are described in [SEEDING.md](SEEDING.md). The tree lists the main modules and is not exhaustive: additional modules follow the same layout.

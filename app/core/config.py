from __future__ import annotations

from functools import lru_cache
from typing import Annotated, Any

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

"""Application settings and configuration helpers."""

# Shortest JWT secret accepted when `ENVIRONMENT` is production (32 hex chars =
# 128 bits; `secrets.token_hex(32)` produces 64).
MIN_PRODUCTION_JWT_SECRET_LENGTH = 32

# Placeholder copied from the documentation and `.env.example`. It is public, so
# it is rejected as a signing secret in every environment.
PLACEHOLDER_JWT_SECRETS = frozenset({"jwt_secret_key"})

class Settings(BaseSettings):
    """
    Central application configuration.

    Values are loaded from real environment variables first and from `.env`
    afterwards. Real environment variables have priority over `.env`.

    This file replaces the old `general_config.py` approach.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = Field(default="Sunreach", alias="APP_NAME")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    environment: str = Field(default="development", alias="ENVIRONMENT")
    debug: bool = Field(default=True, alias="DEBUG")

    # Server
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_reload: bool = Field(default=True, alias="APP_RELOAD")

    # API
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")

    # MongoDB
    mongo_uri: str = Field(..., alias="MONGO_URI")
    mongo_db_name: str = Field(default="news_social_app", alias="MONGO_DB_NAME")
    mongo_users_collection: str = Field(default="users", alias="MONGO_USERS_COLLECTION")
    mongo_refresh_tokens_collection: str = Field(
        default="refresh_tokens",
        alias="MONGO_REFRESH_TOKENS_COLLECTION",
    )
    mongo_saved_lists_collection: str = Field(
        default="saved_lists",
        alias="MONGO_SAVED_LISTS_COLLECTION",
    )
    mongo_list_posts_collection: str = Field(
        default="list_posts",
        alias="MONGO_LIST_POSTS_COLLECTION",
    )
    mongo_user_lists_collection: str = Field(
        default="user_lists",
        alias="MONGO_USER_LISTS_COLLECTION",
    )

    mongo_posts_collection: str = Field(default="posts", alias="MONGO_POSTS_COLLECTION")
    mongo_follows_collection: str = Field(default="follows", alias="MONGO_FOLLOWS_COLLECTION")
    mongo_forum_memberships_collection: str = Field(
        default="forum_memberships",
        alias="MONGO_FORUM_MEMBERSHIPS_COLLECTION",
    )
    mongo_forums_collection: str = Field(default="forums", alias="MONGO_FORUMS_COLLECTION")
    mongo_media_collection: str = Field(default="media", alias="MONGO_MEDIA_COLLECTION")
    mongo_post_interactions_collection: str = Field(
        default="post_interactions",
        alias="MONGO_POST_INTERACTIONS_COLLECTION",
    )
    mongo_post_comments_collection: str = Field(
        default="post_comments",
        alias="MONGO_POST_COMMENTS_COLLECTION",
    )
    mongo_notifications_collection: str = Field(
        default="notifications",
        alias="MONGO_NOTIFICATIONS_COLLECTION",
    )
    mongo_trends_collection: str = Field(default="trends", alias="MONGO_TRENDS_COLLECTION")
    mongo_history_collection: str = Field(default="history", alias="MONGO_HISTORY_COLLECTION")
    
    # JWT
    jwt_secret_key: SecretStr = Field(..., alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    
    access_token_expire_minutes: int = Field(
        default=15,
        alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    refresh_token_expire_days: int = Field(
        default=30,
        alias="REFRESH_TOKEN_EXPIRE_DAYS",
    )
    
    # CORS
    cors_allowed_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:3000",
            "http://127.0.0.1:5173",
            "http://127.0.0.1:3000",
        ],
        alias="CORS_ALLOWED_ORIGINS",
    )

    # Anti-abuse middleware
    abuse_window: int = Field(default=60, alias="ABUSE_WINDOW")
    abuse_threshold: int = Field(default=100, alias="ABUSE_THRESHOLD")
    abuse_base_ban: int = Field(default=300, alias="ABUSE_BASE_BAN")
    abuse_ban_factor: int = Field(default=2, alias="ABUSE_BAN_FACTOR")
    rate_limit: str = Field(default="100/minute", alias="RATE_LIMIT")

    # External services
    firebase_enabled: bool = Field(default=False, alias="FIREBASE_ENABLED")
    google_application_credentials: str | None = Field(
        default=None,
        alias="GOOGLE_APPLICATION_CREDENTIALS",
    )

    # Media storage
    storage_driver: str = Field(default="local", alias="STORAGE_DRIVER")
    public_base_url: str = Field(default="http://localhost:8000", alias="PUBLIC_BASE_URL")
    local_media_dir: str = Field(default=".dev-media", alias="LOCAL_MEDIA_DIR")
    local_media_route: str = Field(default="/simulated-media", alias="LOCAL_MEDIA_ROUTE")
    max_media_size_bytes: int = Field(
        default=209_715_200,
        alias="MAX_MEDIA_SIZE_BYTES",
    )
    minio_endpoint: str = Field(..., alias="MINIO_ENDPOINT")
    minio_access_key: str = Field(..., alias="MINIO_ACCESS_KEY")
    minio_secret_key: SecretStr = Field(..., alias="MINIO_SECRET_KEY")
    minio_bucket: str = Field(..., alias="MINIO_BUCKET")
    minio_secure: bool = Field(default=False, alias="MINIO_SECURE")
    media_url_ttl_minutes: int = Field(default=30, alias="MEDIA_URL_TTL_MINUTES")

    @field_validator(
        "debug",
        "app_reload",
        "firebase_enabled",
        "minio_secure",
        mode="before",
    )
    @classmethod
    def parse_bool(cls, value: Any) -> bool:
        if isinstance(value, bool):
            return value

        if isinstance(value, str):
            normalized = value.strip().lower()
            # Accept deployment labels as well as conventional boolean strings.
            if normalized in {"1", "true", "yes", "y", "on", "debug", "development"}:
                return True
            if normalized in {"0", "false", "no", "n", "off", "release", "production"}:
                return False

        return value

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_allowed_origins(cls, value: Any) -> list[str]:
        # NoDecode keeps Pydantic from JSON-decoding this comma-separated env value first.
        if value is None:
            return []

        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]

        if isinstance(value, list):
            return [str(origin).strip() for origin in value if str(origin).strip()]

        if isinstance(value, tuple):
            return [str(origin).strip() for origin in value if str(origin).strip()]

        raise TypeError("CORS_ALLOWED_ORIGINS must be a comma-separated string or a list.")

    @property
    def is_development(self) -> bool:
        return self.environment.lower() in {"dev", "development", "local"}

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"prod", "production"}

    @model_validator(mode="after")
    def reject_unsafe_settings(self) -> Settings:
        """Refuse to start with a public secret or, in production, dev settings.

        `ENVIRONMENT=production` turns on the stricter checks; the example JWT
        secrets are rejected everywhere because anyone can read them.
        """
        secret = self.jwt_secret
        problems: list[str] = []

        if secret.strip().lower() in PLACEHOLDER_JWT_SECRETS:
            problems.append(
                "JWT_SECRET_KEY is an example value; generate one with "
                '`python -c "import secrets; print(secrets.token_hex(32))"`'
            )

        if self.is_production:
            if self.debug:
                problems.append("DEBUG must be false in production")
            if len(secret) < MIN_PRODUCTION_JWT_SECRET_LENGTH:
                problems.append(
                    "JWT_SECRET_KEY must have at least "
                    f"{MIN_PRODUCTION_JWT_SECRET_LENGTH} characters in production"
                )
            if "*" in self.cors_allowed_origins:
                problems.append(
                    "CORS_ALLOWED_ORIGINS must not contain '*' in production"
                )

        if problems:
            raise ValueError("Unsafe configuration: " + "; ".join(problems) + ".")

        return self

    @property
    def jwt_secret(self) -> str:
        return self.jwt_secret_key.get_secret_value()


@lru_cache
def get_settings() -> Settings:
    """Return a singleton Settings instance loaded from environment or .env."""
    return Settings()
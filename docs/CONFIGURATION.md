# Configuration

Create a `.env` file in the backend root (copy `.env.example`). Example:

```env
# Application
APP_NAME=Sunreach
APP_VERSION=0.1.0
APP_HOST=0.0.0.0
APP_PORT=8000
APP_RELOAD=true

# MongoDB
MONGO_URI=Uri_mongoDB
MONGO_DB_NAME=news_social_app

MONGO_USERS_COLLECTION=users
MONGO_REFRESH_TOKENS_COLLECTION=refresh_tokens
MONGO_POSTS_COLLECTION=posts
MONGO_FOLLOWS_COLLECTION=follows
MONGO_FORUM_MEMBERSHIPS_COLLECTION=forum_memberships
MONGO_FORUMS_COLLECTION=forums
MONGO_MEDIA_COLLECTION=media
MONGO_POST_INTERACTIONS_COLLECTION=post_interactions
MONGO_POST_COMMENTS_COLLECTION=post_comments
MONGO_SAVED_LISTS_COLLECTION=saved_lists
MONGO_LIST_POSTS_COLLECTION=list_posts
MONGO_USER_LISTS_COLLECTION=user_lists

# JWT
JWT_SECRET_KEY=JWT_secret_key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=30

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000

# Anti-abuse / rate limiting
ABUSE_WINDOW=60
ABUSE_THRESHOLD=100
ABUSE_BASE_BAN=300
ABUSE_BAN_FACTOR=2
RATE_LIMIT=100/minute

# External services
FIREBASE_ENABLED=false
GOOGLE_APPLICATION_CREDENTIALS=

# Media storage
STORAGE_DRIVER=local
# ⚠️ Must match the frontend's VITE_MEDIA_ORIGIN exactly (see frontend .env.example).
PUBLIC_BASE_URL=http://localhost:8000
LOCAL_MEDIA_DIR=.dev-media
LOCAL_MEDIA_ROUTE=/simulated-media
MAX_MEDIA_SIZE_BYTES=209715200

# MinIO / S3-compatible (prepared for later)
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=devuser
MINIO_SECRET_KEY=devpassword
MINIO_BUCKET=media
MINIO_SECURE=false
MEDIA_URL_TTL_MINUTES=30
```

`.env.example` lists the configuration currently used by the running app.
Copy it to `.env`, replace its placeholder values, and adjust settings for
your local setup. Never commit real credentials.

`ACCESS_TOKEN_EXPIRE_MINUTES` controls the lifetime of access JWTs; its default
is 15 minutes. Keep the variable if you need a different lifetime.

`ENVIRONMENT` selects the startup safety checks. With `ENVIRONMENT=production`
the app refuses to start if `DEBUG` is true, if `JWT_SECRET_KEY` has fewer than
32 characters, or if `CORS_ALLOWED_ORIGINS` contains `*`. Any other value
(`development` by default) skips those checks, so set it explicitly on a real
deployment. The placeholder JWT secret (`JWT_secret_key`) is rejected in every
environment.

`DEBUG` and `API_V1_PREFIX` are declared in `app/core/config.py` but are not
applied by the running app beyond that check: `DEBUG` is not passed to FastAPI,
and `app/main.py` mounts the router at the fixed `/api/v1` prefix. They are
omitted from `.env.example` until those settings are wired into application
startup.

Generate a local JWT secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Do not use the default or example secret outside local development.

`JWT_SECRET_KEY` signs access and refresh tokens and keys the HMAC that hashes
stored refresh tokens. It is **not** used for passwords: password hashes are
Argon2id with their own random salt, so the seeded users keep working for
anyone, whatever secret they configure. Changing the secret only invalidates
existing sessions (everyone has to log in again).

See [MEDIA_STORAGE.md](MEDIA_STORAGE.md) for the media variables and [SEEDING.md](SEEDING.md) for the variables read by the data generators.

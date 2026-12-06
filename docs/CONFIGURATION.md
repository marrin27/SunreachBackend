# Configuration

Create a `.env` file in the backend root (copy `.env.example`). Example:

```env
# Application
APP_NAME=Sunreach
APP_VERSION=0.1.0
APP_HOST=0.0.0.0
APP_PORT=8000
APP_RELOAD=true

ENVIRONMENT=development
DEBUG=true

API_V1_PREFIX=/api/v1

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

The full set of variables with defaults is also available in `.env.example`. Copy it to `.env` and adjust the values to match your local setup. Never commit real credentials.

Generate a local JWT secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Do not use the default or example secret outside local development.

See [MEDIA_STORAGE.md](MEDIA_STORAGE.md) for the media variables and [SEEDING.md](SEEDING.md) for the variables read by the data generators.

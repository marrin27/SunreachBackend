# News Social API

Backend API for a news-oriented social platform built with FastAPI, Python 3.13 and MongoDB.

The project is currently in its initial backend stage. The first implemented area is authentication: users can log in with an email address or handle and receive a signed Bearer access token.

## Tech stack

- Python 3.13
- FastAPI
- PyMongo Async API
- MongoDB
- Pydantic v2
- Pydantic Settings
- JWT authentication
- Argon2 password hashing

## Initial project structure

```txt
app/
├── main.py
├── api/
│   └── v1/
│       ├── router.py
│       ├── auth.py
│       └── health.py
├── core/
│   ├── config.py
│   └── security.py
├── database/
│   └── mongodb.py
├── dependencies/
│   ├── auth.py
│   ├── mongodb.py
│   └── services.py
├── mappers/
│   └── user_mapper.py
├── models/
│   ├── auth.py
│   └── user.py
├── repositories/
│   └── users_repository.py
├── services/
│   └── auth_service.py
└── utils/
    └── normalization.py
```

## Requirements

Create a virtual environment with Python 3.13 and install the dependencies from `requirements.txt`.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks script execution, run this once in the project terminal:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

For Command Prompt instead of PowerShell:

```bat
py -3.13 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Environment variables

Copy the example file:

```powershell
copy .env.example .env
```

Then edit `.env` and replace sensitive values:

```env
JWT_SECRET_KEY=replace_with_a_secure_random_secret
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=news_social_app
```

Generate a local JWT secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

## Run the API

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Default local URLs:

```txt
API:  http://localhost:8000
Docs: http://localhost:8000/docs
```

## Health endpoints

```txt
GET /api/v1/healthz
GET /api/v1/readyz
```

`/healthz` checks that the API process is alive.

`/readyz` checks that the API can reach MongoDB.

## Authentication endpoints

```txt
POST /api/v1/auth/login
GET  /api/v1/auth/me
```

Example login request:

```json
{
  "identifier": "@BilbaoVigilante",
  "password": "DevPassword123!"
}
```

Example authenticated request:

```http
GET /api/v1/auth/me
Authorization: Bearer YOUR_ACCESS_TOKEN
```

## Seed profiles

The updated seed file is:

```txt
profiles.with-auth-fields.json
```

Each profile includes public profile data and the internal fields required for authentication:

```txt
handleNormalized
email
emailNormalized
passwordHash
isActive
```

The development password used for the generated seed profiles is:

```txt
DevPassword123!
```

This password is only for local development data. In real registration flows, each user password must be hashed individually before being stored.

## Security notes

- Never commit `.env`.
- Keep `.env.example` committed because it documents the required variables without exposing secrets.
- Never store plain-text passwords.
- Never expose `passwordHash`, `emailNormalized`, `handleNormalized` or `isActive` in public API responses.
- Use a strong `JWT_SECRET_KEY` outside local development.

# SunreachBackend

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL%20v3-blue.svg)](LICENSE)
![Status](https://img.shields.io/badge/status-early%20alpha-orange)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Frontend](https://img.shields.io/badge/frontend-SunreachFrontend-61dafb)](https://github.com/marrin27/SunreachFrontend)

**SunreachBackend** is the backend API powering the **Sunreach** social news platform.

Built with **FastAPI**, **MongoDB**, and modern Python technologies, it provides authentication, business logic, media management, persistence, and the REST API consumed by the frontend application.

> ⚠️ **Important Notice for Contributors**
> This project is currently in an **early, incomplete, and highly active development phase (Early Alpha)**. Breaking changes may occur while the architecture evolves.

## ✨ What it covers

- **Authentication and sessions:** login with email, handle with `@`, or handle without `@`; Argon2 password verification; JWT access tokens; rotating refresh tokens stored in MongoDB; logout by refresh-token revocation; current-user lookup with Bearer authentication.
- **Users and posts:** public profiles, followed users (full and compact), public post detail, and post interactions (votes and reposts).
- **Forums, search and explore:** joined/discoverable forums and their posts, forum/people/news search, trends, notifications and viewing history.
- **Media:** upload, metadata and deletion through a storage abstraction.
- **Lists:** user lists, saved public lists, and sorted, paginated list posts with a stored preview and post count.
- **Seed data:** example collections plus Python generators that produce them.

## 🛠️ Tech Stack

- Python 3.13, FastAPI, Pydantic v2 and Pydantic Settings
- MongoDB through the PyMongo Async API
- PyJWT and Argon2 password hashing through `pwdlib[argon2]`
- SlowAPI rate limiting
- Cursor-based pagination for posts, forums, and user posts

## 🔗 Ecosystem

Sunreach is split in two repositories that are developed together:

| Repository | Role | Stack |
| :--- | :--- | :--- |
| [SunreachFrontend](https://github.com/marrin27/SunreachFrontend) | User interface: routing, views and client-side state. | React 19, Vite |
| [SunreachBackend](https://github.com/marrin27/SunreachBackend) (this repository) | REST API: authentication, business logic, persistence and media. | FastAPI, MongoDB |

To run the full application, start the backend first (see its Quick Start) and then the frontend. Both repositories are in early alpha: use the `main` branch of each one, and matching release tags once they are published.

Two settings must match across them: the backend's `PUBLIC_BASE_URL` and the frontend's `VITE_MEDIA_ORIGIN`. The `collections/` directory is identical in both (see `collections/DATA_GUIDE.md`).

Requests hit `api/`, dependency providers wire `services/`, which call `repositories/` to persist data. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the diagram and the project structure.

## 🚀 Quick Start

Requirements: Python 3.13 and a MongoDB instance.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks script execution, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once. For Command Prompt use `.venv\Scripts\activate.bat` instead.

Copy `.env.example` to `.env` and adjust it (see [docs/CONFIGURATION.md](docs/CONFIGURATION.md); never commit real credentials). Then seed the example data and start the API:

```powershell
python scripts\seed_database.py
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

```txt
API:    http://localhost:8000
Docs:   http://localhost:8000/docs
Health: GET /api/v1/healthz  (process alive)
        GET /api/v1/readyz   (MongoDB reachable)
```

The seed videos are not included in the repository. To generate synthetic ones with audio (requires [ffmpeg](https://ffmpeg.org/) in your `PATH`):

```powershell
python scripts\generate_test_videos.py
```

Seeding is optional: `collections/` only saves you from generating the data from scratch, and the API runs against your own data as long as it follows [docs/DATA_MODEL.md](docs/DATA_MODEL.md). `seed_database.py` clears and reloads the collections it supports, so do not run it against a database whose data you want to keep.

The seeded users share the example password `DevPassword123!`; it exists only for local development.

## 📚 Documentation

| Document | Content |
| ---------- | --------- |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Runtime diagram and project structure |
| [docs/CONFIGURATION.md](docs/CONFIGURATION.md) | Environment variables and secrets |
| [docs/API.md](docs/API.md) | All `/api/v1` endpoints: auth, users, lists, posts, comments, forums, search, explore, notifications, history |
| [docs/MEDIA_STORAGE.md](docs/MEDIA_STORAGE.md) | Storage drivers and media endpoints |
| [docs/DATA_MODEL.md](docs/DATA_MODEL.md) | MongoDB collections and fields |
| [docs/SEEDING.md](docs/SEEDING.md) | Seeding, data generators, and maintenance scripts |

Project policies: CONTRIBUTING.md, CODE_OF_CONDUCT.md, SECURITY.md, AUTHORS.md, DCO and LICENSE.

## 🔒 Security Notes

- Never commit `.env`.
- Use a strong `JWT_SECRET_KEY` outside local development.
- Store only password hashes and refresh-token hashes, never plain-text values.
- Never expose `passwordHash`, `emailNormalized`, `handleNormalized`, refresh-token documents, or `isActive` in public API responses.
- Keep access-token lifetimes short and rely on refresh-token rotation for longer sessions.
- The passwords, emails (`@news-social.local`) and hashes in the example collections are fictional development data. The hashes do not depend on `JWT_SECRET_KEY`, so anyone can log in with the example password using their own `.env`.

## 🤝 Code Quality & Contribution Policies

Before opening a Pull Request, please ensure:

- Run `python -m ruff check .` successfully.
- Run `python -m pytest -q` successfully.
- Keep commits signed using the Developer Certificate of Origin (DCO).
- Follow the project's `CODE_OF_CONDUCT.md`.
- Report security issues according to `SECURITY.md`.

## 📄 License & Shared Ownership

This project is open-source software distributed under the terms of the **GNU AGPL v3 (Affero General Public License)**.

- **Authorship Rights:** You maintain individual ownership of your specific contributions, and your profile will be recorded inside `AUTHORS.md`.
- **Contributions:** By contributing to this project, you agree that your contributions will be licensed under the GNU AGPL v3 (or any later version), while retaining copyright over your own contributions.
- **Copyleft Security:** Under AGPL v3 terms, anyone hosting a modified version of this backend or its companion frontend as a network service **is legally bound to make their source code adjustments publicly available**.
- Full text documentation can be read inside the `LICENSE` file.

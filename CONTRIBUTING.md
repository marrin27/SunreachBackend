# 🤝 Contributing to SunreachBackend

Thank you for your interest in contributing to Sunreach! Every contribution, no matter how small, helps improve the project.

Before you get started, please review this guide. It ensures a smooth, secure, and highly efficient workflow for both you and the maintainers.

SunreachBackend is an early-alpha FastAPI service. Breaking changes may still occur; check the current issues before opening a new one.

---

## 📜 Code of Conduct

This project is committed to providing a welcoming, respectful, and inclusive environment for everyone.

By participating, you agree to abide by the project's `CODE_OF_CONDUCT.md`.

---

## 🧭 Project Scope

This repository contains the **backend API** for **Sunreach**: authentication, business logic, media management, persistence and the REST API consumed by the frontend.

* **The Mission:** Build a clean, secure, well-tested and documented API.
* **The Architecture:** Requests hit `api/`, dependency providers in `dependencies/` wire `services/`, and services call `repositories/` to persist data. See `docs/ARCHITECTURE.md`.

Contributions should fit the existing API, MongoDB data model, and Python conventions of this repository.

---

## ⚡ Quick Developer Onboarding

### 1. Prerequisites

* Python 3.13
* A local MongoDB instance

### 2. Local Environment Setup

```powershell
# 1. Fork this repository on GitHub and clone your fork:
git clone https://github.com/<your-username>/SunreachBackend.git
cd SunreachBackend

# 2. Create a virtual environment and install the dependencies:
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt

# 3. Create your local configuration:
Copy-Item .env.example .env
```

Edit `.env` for your local MongoDB and development settings before running the application (see `docs/CONFIGURATION.md`). The example collection data and shared seed password are for local development only. Never commit `.env`, real credentials, production records, or generated local media.

Start the API from the repository root:

```powershell
python scripts\seed_database.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API and interactive docs are available at `http://localhost:8000` and `http://localhost:8000/docs`.

---

## 🐞 Reporting Bugs

Before opening a bug report, please:

* Search the existing Issues to avoid duplicates.
* Ensure the problem can be reproduced consistently.
* Include clear reproduction steps (request, response and status code).
* Include your Python and MongoDB versions and operating system when relevant.

Use the repository's [issue forms](https://github.com/marrin27/SunreachBackend/issues/new/choose) for reproducible bugs.

## 💡 Suggesting New Features

We welcome ideas for improving Sunreach.

When suggesting a feature, please:

* Clearly explain the problem your proposal solves.
* Describe the expected behavior, including the request and response shapes.
* Keep proposals focused on a single feature.

Open or comment on an issue before substantial changes.

---

## 💬 Questions & Conversation

Use [GitHub Discussions](https://github.com/marrin27/SunreachBackend/discussions) for questions, ideas, and open-ended conversation about the project. Use issues for reproducible bugs and concrete feature requests.

Discussions are public: do not post private or sensitive information, and follow the `CODE_OF_CONDUCT.md` in every space.

---

## 🔀 Branch Naming

To keep the network graph clean, always branch off from `main` using the following strict format: `type/short-descriptive-slug`.

| Branch Type | Target Domain | Example Reference |
| :--- | :--- | :--- |
| `feature/` | New endpoints or capabilities. | `feature/list-sorting` |
| `fix/` | Bug remedies. | `fix/comment-cursor-pagination` |
| `refactor/` | Structural code adjustments without behavior changes. | `refactor/post-repository-cleanup` |
| `data/` | Seed collections and data generators. | `data/add-list-generators` |
| `test/` | Adding or improving pytest specifications. | `test/auth-refresh-rotation` |
| `docs/` | Updates restricted strictly to markdown files. | `docs/update-data-model` |

---

## 💾 Commit Messages

Sunreach follows the **Conventional Commits** specification.

Please write commit messages using the following format:

```text
type: short description
```

Examples:

* `feat: add list sorting`
* `fix: resolve comment cursor pagination`
* `refactor: simplify post repository`
* `docs: update data model`
* `test: add refresh token rotation tests`
* `data: regenerate saved lists`

Write commit messages in the imperative mood using lowercase.

Please keep commit messages concise and focused on a single logical change.

---

## 🧹 Coding Guidelines

To keep the codebase consistent:

* Follow the Ruff configuration without disabling rules.
* Write small, focused functions and modules.
* Prefer reusable helpers over duplicated logic.
* Remove unused imports, variables, and commented code before submitting a Pull Request.
* Add or update tests for behavior changes.
* Do not commit debugging code (`print()` calls, temporary helpers) in `app/`.

---

## 📐 Backend Architecture Guidelines

To prevent architectural drift, all contributions must strictly abide by these guardrails:

* **Layered Flow:** Routes in `app/api/` stay thin; business logic lives in `app/services/` and database access in `app/repositories/`.
* **Validated Contracts:** Request and response shapes are Pydantic models. Never expose `passwordHash`, `emailNormalized`, `handleNormalized`, refresh-token documents or `isActive` in public responses.
* **Tunable Constants:** Limits and page sizes go in `app/core/tuning.py`, and deployment settings in `.env` through `app/core/config.py` (see `docs/TUNING.md`), not inline.
* **Documentation in Sync:** Keep `docs/API.md`, `docs/DATA_MODEL.md` and `docs/CONFIGURATION.md` up to date when a change affects request/response shapes, persistence or settings.
* **No Secrets:** Store configuration and credentials in environment variables, never in code.

---

## 📊 Seed Data

* Seed collections (`collections/`) are produced by the generators in `scripts/data_generators/`. Change the generator, not the JSON.
* The frontend repository carries an identical copy of `collections/` and equivalent Node generators: keep both in sync when data or generators change (see `collections/DATA_GUIDE.md`).
* Run `python scripts\check_collections_integrity.py` after regenerating.
* **Security Lock:** Under no circumstances should real personal records, private credentials, or live API security hashes be committed.
* Do not commit videos or other media files you do not have the right to redistribute. Test videos are generated locally with `scripts\generate_test_videos.py`.
* Keep generated data deterministic whenever possible to simplify testing.

---

## 🧪 Before Opening a Pull Request

Before opening a Pull Request, ensure the project passes all local quality checks.

Our CI pipeline will automatically reject Pull Requests that fail these validations.

```powershell
# Lint the code base:
python -m ruff check .

# Run the test suite:
python -m pytest -q
```

---

## 🚀 Submitting a Pull Request (PR)

1. Ensure all local checks pass.
2. Keep the Pull Request focused on a single logical change and avoid unrelated formatting or generated data changes.
3. Link the related Issue whenever applicable.
4. Open your [Pull Request](https://github.com/marrin27/SunreachBackend/pulls) against `main`.
5. Complete the Pull Request template.

```markdown
### Summary
- Brief bulleted summary highlighting the specific changes introduced.

### Rationale
- Why is this change required? What open issue does this resolve?

### Verification Checklist
- [ ] Ran `python -m ruff check .` and it passed.
- [ ] Ran `python -m pytest -q` and all tests passed.
- [ ] Updated the documentation if request/response shapes, persistence, settings or seed data changed.
```

---

## ✍️ Developer Certificate of Origin (DCO)

Sunreach uses the **Developer Certificate of Origin (DCO)**.

By signing off your commits, you certify that you have the right to submit your contribution under the project's license.

Every commit must include a `Signed-off-by` line.

Pull Requests containing unsigned commits may be rejected until all commits are properly signed.

Create signed commits using:

```powershell
git commit -s -m "Your commit message"
```

Git will automatically append:

```text
Signed-off-by: Your Name <your.email@example.com>
```

If you forgot to sign a commit:

```powershell
git commit --amend --signoff
```

If you do not want your personal email in public commit metadata, configure Git to use the GitHub-provided noreply address for your commits.

For more information, see the `DCO` file included in this repository.

---

## 🔐 Reporting Security or Conduct Concerns

Do not report security vulnerabilities in public issues. Use the private vulnerability reporting option described in [SECURITY.md](SECURITY.md). For community conduct concerns, follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). These routes use GitHub; no personal or project email address is required.

---

## 📄 License

Unless explicitly stated otherwise, all accepted contributions will be licensed under the GNU Affero General Public License v3.0 or any later version, consistent with the project's LICENSE file.

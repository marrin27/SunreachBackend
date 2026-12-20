# Contributing to SunreachBackend

SunreachBackend is an early-alpha FastAPI service. Contributions should fit
the existing API, MongoDB data model, and Python conventions in this
repository. Breaking changes may still occur; check the current issues before
opening a new one. Use the repository's [issue forms](https://github.com/marrin27/SunreachBackend/issues/new/choose)
for questions, bug reports, feature requests, and documentation feedback, and
continue code-specific discussions in the relevant issue or pull request.
GitHub Discussions are not currently enabled for this repository.

## Development setup

Use Python 3.13 and a local MongoDB instance.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Edit `.env` for your local MongoDB and development settings before running the
application. The example collection data and shared seed password are for
local development only. Never commit `.env`, real credentials, production
records, or generated local media.

Start the API from the repository root:

```powershell
python scripts\seed_database.py
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API and interactive docs are available at `http://localhost:8000` and
`http://localhost:8000/docs`.

## Before opening a pull request

Run the same checks used by CI:

```powershell
python -m ruff check .
python -m pytest -q
```

Add or update tests for behavior changes. Keep API and data-model documentation
in sync when a change affects request/response shapes, persistence, settings,
or seed data. Keep changes focused and avoid unrelated formatting or generated
data changes.

Open or comment on a [GitHub issue](https://github.com/marrin27/SunreachBackend/issues/new/choose)
before substantial changes, then submit a [pull request](https://github.com/marrin27/SunreachBackend/pulls)
using the repository template. Explain the behavior changed and include the
exact checks you ran.

## Commit sign-off

This repository follows the Developer Certificate of Origin. Sign off each
commit with `git commit -s`; the sign-off confirms that you have the right to
submit the contribution under the project license. If you do not want your
personal email in public commit metadata, configure Git to use the GitHub-
provided noreply address for your commits.

## Reporting security or conduct concerns

Do not report security vulnerabilities in public issues. Use the private
vulnerability reporting option described in [SECURITY.md](SECURITY.md). For
community conduct concerns, follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
These routes use GitHub; no personal or project email address is required.

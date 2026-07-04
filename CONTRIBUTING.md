# Contributing to Sunreach Backend

Thank you for contributing to Sunreach Backend. Community collaboration helps keep this API reliable, secure, and maintainable.

Before you begin, please read this guide so your work fits the project structure and review process.

## Scope and philosophy

This repository contains the backend API for a news-oriented social platform built with FastAPI and MongoDB.

The same contribution philosophy still applies: keep the project clear, secure, modular, and easy to maintain. The difference is that here we apply it to API design, services, persistence, and runtime behavior rather than UI components.

The main goals are:

- Keep the API clean, modular, and easy to evolve.
- Preserve a clear separation between routing, business logic, and persistence.
- Make changes that are easy to review, test, and maintain.
- Favor reliability and backward compatibility when changing existing behavior.

## Prerequisites

Make sure the following tools are available locally:

- Python 3.13+
- pip
- MongoDB running locally or reachable through your environment
- Git

## Local setup

```bash
git clone <your-fork-url>
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a local environment file named `.env` in the project root and configure the required variables before running the API.

Example:

```env
APP_NAME=News Social API
APP_VERSION=0.1.0
APP_HOST=0.0.0.0
APP_PORT=8000
APP_RELOAD=true

MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=development

JWT_SECRET_KEY=replace_with_a_secure_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=15
REFRESH_TOKEN_EXPIRE_DAYS=30
```

Run the service locally:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Branch naming

Create branches from `main` using a clear, consistent format:

- `feature/short-descriptive-slug`
- `fix/short-descriptive-slug`
- `refactor/short-descriptive-slug`
- `docs/short-descriptive-slug`
- `test/short-descriptive-slug`

Examples:

- `feature/auth-refresh-token-flow`
- `fix/media-upload-validation`
- `refactor/user-repository-layer`

## Commit messages

Use short, semantic commit messages in lowercase and imperative mood:

- `feat: add refresh token rotation support`
- `fix: resolve media deletion authorization issue`
- `refactor: extract feed parsing into service layer`
- `docs: update local setup instructions`
- `test: add coverage for auth login edge cases`

## Backend architecture guardrails

Please keep the codebase aligned with these conventions:

- Keep API routes in `app/api/` thin and focused on request/response handling.
- Put business rules in `app/services/`.
- Keep persistence logic in `app/repositories/`.
- Use Pydantic models from `app/models/` for validation and response contracts.
- Prefer dependency injection and reusable helpers over duplicated logic.
- Keep production code free of debug output such as `print()`, `console.log()`, or temporary alerts.

## Security and data handling

Please treat user and system data carefully:

- Never commit secrets, tokens, private keys, passwords, or real personal data.
- Use environment variables for configuration.
- Do not log sensitive information such as access tokens, refresh tokens, or password values.
- Validate inputs and handle errors safely.

## Testing expectations

Before opening a pull request, verify your changes locally:

```bash
pytest
```

If you add or change behavior, add or update tests whenever possible so regressions are easier to catch.

## Pull request checklist

Before submitting a PR, confirm that:

- Your branch is based on the latest `main`.
- Your changes are scoped and documented clearly.
- New behavior is covered by tests when applicable.
- No secrets or local-only configuration are included.
- The API still runs locally and relevant endpoints behave as expected.

Use a PR description like this:

```md
### Summary
- Briefly describe the main changes.

### Rationale
- Explain why the change is needed and what problem it solves.

### Verification
- [ ] Ran local tests
- [ ] Verified relevant endpoints manually
- [ ] Reviewed for security and configuration safety
```

## License

By contributing to this project, you agree that your changes will be distributed under the repository license.

# Contributing to Sunreach

Thank you for your interest in contributing to Sunreach Backend! Every contribution, whether it's code, documentation, testing, or bug reports, helps improve the project.

Before you begin, please read this guide to understand the project's structure, development workflow, and contribution process.

---

## 🤝 Code of Conduct

This project is committed to providing a welcoming, respectful, and inclusive environment for everyone.

By participating, you agree to abide by the project's `CODE_OF_CONDUCT.md`.

---

## Project Scope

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
git clone https://github.com/<your-username>/SunreachBackend.git
cd SunreachBackend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Create a local environment file named `.env` in the project root and configure the required variables before running the API.

Example:

```env
APP_NAME=Sunreach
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

## Reporting Bugs

Before opening a bug report:

- Search existing Issues to avoid duplicates.
- Include clear reproduction steps.
- Describe the expected and actual behavior.
- Include relevant logs or stack traces when appropriate.
- Specify your operating system, Python version, and database version if relevant.

## Suggesting New Features

Feature proposals are always welcome.

When opening a feature request:

- Clearly describe the problem being solved.
- Explain the proposed solution.
- Consider backward compatibility and API consistency.
- Keep proposals focused on a single feature.

## Branch Naming Convention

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

Always branch from the latest version of `main`.

## Commit Messages

Sunreach Backend follows the **Conventional Commits** specification.

Use commit messages in the following format:

```text
type: short description
```

Examples:

- `feat: add refresh token rotation support`
- `fix: resolve media deletion authorization issue`
- `refactor: extract feed parsing into service layer`
- `docs: update local setup instructions`
- `test: add coverage for auth login edge cases`

Keep commit messages concise and focused on a single logical change.

## Backend Architecture Guidelines

Please keep the codebase aligned with these conventions:

- Keep API routes in `app/api/` thin and focused on request/response handling.
- Put business rules in `app/services/`.
- Keep persistence logic in `app/repositories/`.
- Use Pydantic models from `app/models/` for validation and response contracts.
- Prefer dependency injection and reusable helpers over duplicated logic.
- Keep production code free of debug output such as `print()`, `console.log()`, or temporary alerts.
- Prefer asynchronous APIs whenever appropriate.
- Keep database access isolated within repository classes.

## Security and data handling

Please treat user and system data carefully:

- Never commit secrets, tokens, private keys, passwords, or real personal data.
- Use environment variables for configuration.
- Never expose internal stack traces or implementation details through API responses.
- Do not log sensitive information such as access tokens, refresh tokens, or password values.
- Apply the principle of least privilege when introducing new permissions or roles.
- Validate inputs and handle errors safely.

## Testing expectations

Before opening a Pull Request, ensure:

- All existing tests pass.
- New functionality includes tests whenever practical.
- New or modified endpoints have been verified manually.
- The application starts successfully with your changes.

## Submitting a Pull Request

Please ensure your contribution is ready for review before opening a Pull Request.

1. Keep each Pull Request focused on a single logical change.
2. Rebase or update your branch with the latest `main`.
3. Ensure all tests pass.
4. Link the related Issue whenever applicable.
5. Complete the Pull Request template.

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

## ✍️ Developer Certificate of Origin (DCO)

Sunreach Backend uses the **Developer Certificate of Origin (DCO)** instead of a Contributor License Agreement (CLA).

By signing off your commits, you certify that you have the right to submit your contribution under the project's license.

Every commit must include a `Signed-off-by` line.

Create signed commits using:

```bash
git commit -s -m "Your commit message"
```

Git will automatically append:

```text
Signed-off-by: Your Name <your.email@example.com>
```

If you forgot to sign a commit:

```bash
git commit --amend --signoff
```

Pull Requests containing unsigned commits may be rejected until all commits are properly signed.

For more information, see the `DCO` file included in this repository.

## 📄 License

Unless explicitly stated otherwise, all accepted contributions will be licensed under the terms of the **GNU Affero General Public License v3.0 (or any later version)**, consistent with the project's `LICENSE` file.

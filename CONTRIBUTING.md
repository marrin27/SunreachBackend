# 🤝 Contributing to Sunreach (Frontend)

Thank you for taking the time to contribute! Community collaboration is what drives this project forward. 

Before you get started, please review this guide. It ensures a smooth, secure, and highly efficient workflow for both you and the maintainers.

---

## 🧭 Core Philosophy & Scope

This repository hosts the **frontend client only**. Since the production backend is currently detached, the client simulates server synchronization. 
*   **The Mission:** Build an exceptionally clean, accessible, scalable, and modular UI.
*   **The Architecture:** Keep the presentation layer (`src/interfaces/`) fully decoupled from the data layer (`src/repositories/`). This guarantees that when the real REST API goes live, we can swap data clients without breaking the interface.

---

## ⚡ Quick Developer Onboarding

### 1. Environmental Prerequisites
*   Node.js `>=20.9.0`
*   npm `>=10.0.0`

### 2. Local Environment Setup
```bash
# 1. Fork this repository via GitHub, then clone your fork locally:
git clone https://github.com
cd Sunreach

# 2. Install all development dependencies:
npm install

# 3. Spin up the Vite active listener / hot-reload server:
npm run dev
```

---

## 🔀 Branch Lifecycle & Naming Matrix

To keep the network graph clean, always branch off from `main` using the following strict format: `type/short-descriptive-slug`.

| Branch Type | Target Domain | Example Reference |
| :--- | :--- | :--- |
| `feature/` | New UI capabilities or modules. | `feature/language-selector` |
| `fix/` | Bug remedies or visual regressions. | `fix/feed-card-mobile-spacing` |
| `refactor/` | Structural code adjustments without feature mutations. | `refactor/profile-repository-cleanup` |
| `a11y/` | Direct accessibility compliance enhancements. | `a11y/keyboard-traversal-focus` |
| `i18n/` | Localization resources and translation schemas. | `i18n/add-french-dictionary` |
| `test/` | Adding Jest test specifications or pipeline validations. | `test/auth-modal-behavior` |
| `docs/` | Updates restricted strictly to markdown files. | `docs/update-architecture-blueprint` |

---

## 💾 Commits & Semantic Messages

We enforce simple semantic commit patterns. Write your messages in the imperative mood, using lowercase syntax: `type: brief overview`.

*   **New Feature:** `feat: introduce theme toggle switch inside settings shell`
*   **Bug Fix:** `fix: resolve nested scrolling collision on forum viewboards`
*   **Refactor:** `refactor: extract cross-cutting state utilities into standalone custom hooks`
*   **Accessibility:** `a11y: implement aria-live regions on the notification matrix`
*   **Internationalization:** `i18n: decouple visible text selectors from hardcoded interfaces`

---

## 📐 Frontend Architectural Safeguards

To prevent architectural drift while the application relies on mock engines, all contributions must strictly abide by these guardrails:

*   **Decoupled Interfaces:** UI components inside `src/interfaces/` and `src/components/` must **never** import JSON data files natively.
*   **Repository Isolation:** All network simulations, dummy data arrays, and state selectors must live exclusively inside `src/repositories/`, `src/features/`, and `src/mockData/`.
*   **Immutable Contracts:** When creating features, wrap data access inside reusable functional hooks or repository methods. Components should only consume data contracts, never the raw mockup structure.
*   **Zero Stray Logs:** Production code must be clean. **Never leak debugging metrics** (`console.log`, `alert()`) into active files.

---

## 🌐 Specialized Code Assembly Guidelines

### ♿ Accessibility (a11y) Boundaries
*   Enforce fully accessible semantic tags (`<main>`, `<article>`, `<nav>`) over arbitrary layout `<div>` containers.
*   Retain a visible, high-contrast outline focus map for keyboard navigation.
*   Never rely solely on color codes to transmit state changes or errors.
*   For advanced rules, review `docs/ACCESSIBILITY.md`.

### 🌍 Internationalization (i18n) Boundaries
*   Every raw interface text string must pass through the `t(...)` hook orchestration mapped inside `src/i18n/`.
*   **Do not translate dynamic user-generated simulation fields** (such as dummy posts, user text descriptions, comment arrays, or forum mock threads).
*   For advanced rules, review `docs/I18N.md`.

### 📊 Mock Data Assembly
*   Keep mock arrays consistent with future production SQL database schemas.
*   **Security Lock:** Under no circumstances should real personal records, private credentials, or live API security hashes be committed.
*   For advanced rules, review `docs/MOCK_DATA.md`.

---

## 🧪 Pre-Flight Quality Controls

Before dispatching a Pull Request, you must run quality routines locally. **Our CI pipeline execution runners will automatically reject codebases that trigger warnings.**

```bash
# Validate code architecture, structural limits, and ensure no stray console logs exist:
npm run lint

# Confirm that Profile styles do not leak across modules:
npm run check:profile-css-boundaries

# Verify the health of the application by running the Jest test matrix:
npm run test
```

---

## 🚀 Submitting a Pull Request (PR)

1.  Ensure your branch passes all local pre-flight quality checks cleanly.
2.  Open your PR targeting the main repository's `main` branch.
3.  Fill out the standardized blueprint description below:

```markdown
### Summary
- Brief bulleted summary highlighting the specific code mutations introduced.

### Rationale
- Why is this mutation required? What open issue does this resolve?

### Verification Checklist
- [ ] Ran `npm run lint` and all linting protocols passed.
- [ ] Ran `npm run test` and all structural tests passed.
- [ ] Attached graphic screenshots/screencasts if UI layouts were modified.
```

---

## Developer Certificate of Origin (DCO)

This project uses the Developer Certificate of Origin (DCO) instead of a Contributor License Agreement (CLA).

By contributing to this project, you certify that you have the right to submit your contribution under the project's license.

All commits must be signed-off.

To sign your commits:

```bash
git commit -s -m "Your commit message"
```

This automatically adds a line similar to:

```text
Signed-off-by: Your Name <your.email@example.com>
```

If you forgot to sign a commit, you can amend it:

```bash
git commit --amend --signoff
```

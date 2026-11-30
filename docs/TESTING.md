# Testing strategy and verification record

## Test layers

| Layer | Purpose | Tooling |
| --- | --- | --- |
| Unit | Normalization, rules, and presentation helpers | Pytest, Vitest |
| API | Contracts, errors, authorization, filters, pagination | FastAPI TestClient |
| Integration | PostgreSQL constraints, transactions, ETL, security | Pytest + PostgreSQL 18 |
| End to end | Principal journeys through the real UI and API | Playwright + Chromium |
| Delivery | Builds, health, proxy, headers, dependencies | Docker Compose, npm, uv |

SQLite is not accepted as evidence for PostgreSQL behavior. Integration tests
clean only their synthetic keys and safely coexist with populated developer data.

## Final local checkpoint — 2026-11-30

Backend (Python 3.13.18):

- `uv run ruff check .` — passed.
- `uv run ruff format --check .` — passed after formatting 3 files.
- `uv run pytest` — 60 passed in 2.08 seconds.
- `uv build` — wheel and source distribution built.
- `uvx pip-audit` — no known vulnerabilities found.

Frontend:

- `npm run lint` — passed.
- `npm test` — 2 files, 4 tests passed.
- `npm run build` — TypeScript and Vite production build passed.
- `npm audit --audit-level=high` — zero known vulnerabilities.

Full stack:

- `npm run test:e2e` — 7 Chromium tests passed against Compose.
- `docker compose config --quiet` — passed.
- `docker compose build` — both application images built.
- `docker compose up -d` — all three services became healthy.
- Nginx returned 200 for `/`, proxied `/ready`, authenticated a synthetic VIEWER,
  and supplied the expected CSP.

## End-to-end journeys

The Playwright suite uses unique synthetic identifiers and environment-only
passwords. It verifies login/dashboard, municipality search/detail, reports,
agreement and transfer creation, valid and inconsistent imports, SHA-256 replay,
VIEWER restrictions in UI/API, ADMIN user creation and audit visibility, logout
with old-token `401`, and mobile navigation.

Screenshots are generated only with `CAPTURE_SCREENSHOTS=1`. Trace, screenshot,
and video artifacts are retained locally on failure.

## Commands

From `backend/`:

```powershell
uv sync --dev
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv run pytest -m integration
uv build
```

From `frontend/`:

```powershell
npm ci
npm run lint
npm test
npm run build
npm audit --audit-level=high
npx playwright install chromium
$env:E2E_ANALYST_PASSWORD = "<synthetic local password>"
$env:E2E_VIEWER_PASSWORD = "<synthetic local password>"
npm run test:e2e
```

GitHub Actions recreates these pipelines from an empty PostgreSQL service and
generates/masks its synthetic E2E password at runtime. CI definitions are present
but were not remotely executed because push/publication was not authorized.

Container vulnerability scanning, load testing, and a browser matrix are sensible
future additions once a deployment target exists.

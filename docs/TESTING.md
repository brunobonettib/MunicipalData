# Testing strategy and verification record

## Phase 11 publication checkpoint — 2026-12-04

The complete local gate was repeated against a fresh PostgreSQL 18 database named
`municipaldata_phase11_test`, exposed only on loopback port 55434. The backend
reported 92/92 tests and 90% coverage; every critical-module threshold, Ruff
check/format, Alembic drift check, wheel/sdist build, and `pip-audit` passed.

The frontend reported 4/4 Vitest tests, successful Prettier, ESLint and
TypeScript/Vite build checks, and zero high-severity npm findings. Eight Chromium
journeys passed against the rebuilt isolated stack on loopback port 18081. The
suite generated six visually inspected portfolio images. All isolated services
were healthy before being stopped with their volume retained; the principal
stack's `/ready` endpoint still returned database `available` afterward.

## Test layers

| Layer | Purpose | Tooling |
| --- | --- | --- |
| Unit | Normalization, schemas, security primitives, exact money | Pytest, Vitest |
| API | Contracts, CSRF/cookies, authorization, audit rollback | FastAPI TestClient |
| Integration | Constraints, transactions, seed and concurrency | Pytest + PostgreSQL 18 |
| End to end | Principal journeys, mobile keyboard and accessibility | Playwright + Chromium + axe |
| Delivery | Builds, proxy limits, bindings, migrations, dependencies | Docker Compose, npm, uv |

SQLite is not accepted as evidence for PostgreSQL behavior. Integration tests
require both a database name ending in `_test` and
`MUNICIPALDATA_ALLOW_TEST_DATABASE=true`; the fixture refuses to clean anything
before both checks pass. It snapshots exact primary keys and removes only rows
introduced by the current test.

## Final local checkpoint — 2026-12-03

Backend, on a newly created `municipaldata_phase10_final_20261203_test` database:

- `uv run ruff check .` — passed.
- `uv run ruff format --check .` — 87 files formatted.
- `uv run coverage run -m pytest` — **92 passed, 0 skipped** in 4.26 s.
- `uv run coverage report` — **90%**, above the 88% required floor.
- `uv run python tests/check_critical_coverage.py` — all critical thresholds passed.
- `uv run alembic check` — no new upgrade operations.
- `uv build` — wheel and source distribution built.
- `uvx pip-audit` — no known vulnerabilities.

Frontend:

- `npm run format:check` and `npm run lint` — passed.
- `npm test -- --run` — 2 files, **4 tests passed**.
- `npm run build` — TypeScript and Vite production build passed.
- `npm audit --audit-level=high` — zero vulnerabilities.

Full stack and containers:

- `npx playwright test --reporter=line` — **8 Chromium tests passed**.
- Pinned backend/frontend images built; all services healthy.
- Default live ports: web `127.0.0.1:8080`; DB/API not published.
- Proxy upload checks: 2 KiB→201, 5.5 MB→application 413, 7 MB→Nginx 413.
- Seed rerun: marker unchanged, 20 agreements and 40 transfers unchanged.
- Principal DB migrations: zero incompatible amendment rows; functional table
  counts/fingerprints unchanged before/after.

## Concurrency evidence

Real concurrent PostgreSQL sessions cover:

- two competing 75,000 transfers against 100,000 remaining capacity: one commits,
  one receives a controlled conflict;
- concurrent upload of the same content and concurrent promotion;
- two attempts to deactivate/demote administrators, preserving one active ADMIN.

These tests exercise database locks and uniqueness behavior, not an in-memory or
SQLite substitute.

## End-to-end journeys

Playwright uses environment-only passwords and unique synthetic run identifiers.
The serial suite verifies:

1. cookie login, dashboard, municipality detail and report download;
2. agreement and transfer workflows;
3. valid/inconsistent import, promotion and SHA-256 replay;
4. VIEWER UI and API authorization;
5. ADMIN user management, semantic audit, logout and old-token revocation;
6. mobile drawer Escape/focus return;
7. no automatically detected serious WCAG A/AA violation on the dashboard;
8. optional validated screenshot capture.

## Local commands

Use an explicitly created `_test` database and the loopback debug override when
host access to PostgreSQL/API is needed:

```powershell
docker compose -f docker-compose.yml -f docker-compose.debug.yml up -d
Set-Location backend
$env:MUNICIPALDATA_DATABASE_URL = "postgresql+psycopg://municipaldata:<password>@127.0.0.1:55432/municipaldata_test"
$env:MUNICIPALDATA_ALLOW_TEST_DATABASE = "true"
uv run alembic upgrade head
uv run municipaldata-import-ibge --source bundled
uv run coverage run -m pytest
uv run coverage report
```

```powershell
Set-Location frontend
npm ci
npm run format:check
npm run lint
npm test -- --run
npm run build
npm audit --audit-level=high
```

Hosted GitHub Actions were not run because push was prohibited. The workflow is
digest/SHA pinned and its commands were reproduced locally. A browser matrix,
SBOM/container scan, load test, and deployed penetration test remain future
deployment checks, not claims of this local validation.

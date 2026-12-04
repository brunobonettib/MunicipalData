# MunicipalData

[English version](README.en.md)

[![Continuous integration](https://github.com/brunobonettib/MunicipalData/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/brunobonettib/MunicipalData/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

MunicipalData is a full-stack portfolio application for importing, validating,
managing, and analyzing municipal financial data. It combines the 295 official
Santa Catarina municipality references from IBGE with clearly identified
synthetic agreements, transfers, amendments, and users.

The project addresses a common public-data problem: financial spreadsheets arrive
with inconsistent columns, locale-specific numbers, duplicates, and incomplete
records. MunicipalData provides a traceable workflow from safe ingestion and
row-level review to transactional promotion, financial operations, dashboards,
and audit history.

> MunicipalData is an independent demonstration project. It is not an official
> government system and does not contain real financial transactions.

## Product tour

| Authentication | Executive dashboard |
| --- | --- |
| ![Secure login](docs/screenshots/login-desktop.png) | ![Executive dashboard](docs/screenshots/dashboard-desktop.png) |
| Agreements | Import review |
| ![Agreement management](docs/screenshots/agreements-desktop.png) | ![Spreadsheet import](docs/screenshots/imports-desktop.png) |
| Administrative audit | Responsive municipality search |
| ![Audit trail](docs/screenshots/audit-desktop.png) | ![Municipalities on mobile](docs/screenshots/municipalities-mobile.png) |

## What it demonstrates

- Safe, idempotent CSV/XLSX ingestion with row-level diagnostics and no raw-file retention.
- Exact financial rules using Python `Decimal` and PostgreSQL `NUMERIC(16,2)`.
- Agreement, agency, transfer, amendment, history, dashboard, and report flows.
- JWT authentication, Argon2id passwords, token revocation, backend RBAC, and audit events.
- A responsive React interface with accessible dialogs, live API state, charts, filters, and downloads.
- Reproducible delivery with non-root containers, health checks, offline reference data, CI, and Playwright.

## Architecture

```mermaid
flowchart LR
    Browser[React SPA] -->|JSON| Proxy[Nginx]
    Proxy --> API[FastAPI modular monolith]
    API --> Services[Application services]
    Services --> ETL[CSV / XLSX pipeline]
    Services --> Repositories[SQLAlchemy repositories]
    Repositories --> DB[(PostgreSQL 18)]
    API --> Audit[(Audit trail)]
```

| Layer | Main technology |
| --- | --- |
| API and domain | Python 3.13, FastAPI, Pydantic |
| Persistence | PostgreSQL 18, SQLAlchemy 2, Alembic |
| Data processing | Pandas, OpenPyXL, `Decimal` |
| Security | Argon2id, JWT HS256, RBAC, audit log |
| Web interface | React 19, TypeScript 6, Vite 8, Tailwind CSS 4 |
| UI state and charts | TanStack Query, Recharts, Radix UI |
| Delivery | Docker Compose, Nginx, GitHub Actions |
| Verification | Pytest, Ruff, Vitest, ESLint, Playwright |

See [architecture](docs/ARCHITECTURE.md), [technical decisions](docs/DECISIONS.md),
and the [data dictionary](docs/DATA_DICTIONARY.md) for the complete model.

```mermaid
erDiagram
    MUNICIPALITIES ||--o{ AGREEMENTS : receives
    AGENCIES ||--o{ AGREEMENTS : grants
    AGREEMENTS ||--o{ TRANSFERS : contains
    AGREEMENTS ||--o{ AMENDMENTS : changes
    FILE_IMPORTS ||--o{ IMPORT_ROWS : stages
    FILE_IMPORTS ||--o{ IMPORT_ERRORS : reports
    ACCESS_ROLES ||--o{ USERS : authorizes
    USERS o|--o{ AUDIT_EVENTS : performs
```

## Quick start with Docker

Requirements: Docker Desktop with Compose v2.

```powershell
git clone https://github.com/brunobonettib/MunicipalData.git
Set-Location MunicipalData
Copy-Item .env.example .env
# Generate independent values and replace the two placeholders in .env.
$bytes = [byte[]]::new(32)
[Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
[Convert]::ToHexString($bytes)
docker compose up --build -d
docker compose ps
```

The entrypoint applies migrations, imports the bundled official IBGE catalogue,
and leaves demonstration seeding disabled. To initialize the synthetic dataset
once, set `MUNICIPALDATA_RUN_DEMO_SEED=true` before the first startup; a durable
marker prevents later rewrites. Create a local administrator
with a password entered through the secure prompt:

```powershell
docker compose exec backend municipaldata-create-user `
  --email admin.local@municipaldata.invalid `
  --name "Local Administrator" `
  --role ADMIN
```

Open:

- Web application: <http://127.0.0.1:8080>
- Proxied API readiness: <http://127.0.0.1:8080/ready>

Use `docker compose stop` to stop services. Do not use `down -v` when the database
volume must be retained. By default, API and PostgreSQL are private to Compose and
only the web port is bound to loopback. For local API/DB tooling, add the explicit
`docker-compose.debug.yml` override; it binds ports 8000/55432 to loopback only.

## Local development

```powershell
docker compose -f docker-compose.yml -f docker-compose.debug.yml up -d db backend
Set-Location backend
uv sync --dev
uv run alembic upgrade head
uv run municipaldata-import-ibge --source bundled
uv run municipaldata-seed-demo
uv run uvicorn municipaldata.main:app --reload
```

In another terminal:

```powershell
Set-Location frontend
npm ci
npm run dev
```

Vite serves <http://127.0.0.1:5173> and proxies requests to the API. Detailed
instructions are in the [backend](backend/README.md) and [frontend](frontend/README.md) guides.

## API example

After creating a local user, authenticate and query the official catalogue:

```powershell
$credentials = @{
  email = "admin.local@municipaldata.invalid"
  password = Read-Host "Local password"
} | ConvertTo-Json

$session = Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8080/api/v1/auth/login" `
  -ContentType "application/json" -Body $credentials

$headers = @{ Authorization = "Bearer $($session.access_token)" }
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8080/api/v1/municipalities?search=Florianopolis&limit=10" `
  -Headers $headers
```

With the debug override, the interactive contract is available at
<http://127.0.0.1:8000/docs>.

## Data import

The samples contain only synthetic records and intentionally exercise valid,
invalid, duplicate, Brazilian-number, and formula-like inputs.

```mermaid
flowchart LR
    File[CSV or XLSX] --> Limits[Size and content checks]
    Limits --> Normalize[Canonical columns and types]
    Normalize --> Classify[Valid / invalid / duplicate]
    Classify --> Stage[Transactional staging]
    Stage --> Review[Preview and issue report]
    Review --> Promote[Idempotent domain promotion]
```

Repeated content is recognized by SHA-256. Only normalized rows and safe
diagnostics are persisted; raw uploads are never retained.

## Verification

From `backend/`:

```powershell
uv run ruff check .
uv run ruff format --check .
uv run coverage run -m pytest
uv run coverage report
uv build
```

From `frontend/`:

```powershell
npm run format:check
npm run lint
npm test
npm run build
npm audit --audit-level=high
$env:E2E_ANALYST_PASSWORD = "<local synthetic password>"
$env:E2E_VIEWER_PASSWORD = "<local synthetic password>"
$env:E2E_ADMIN_PASSWORD = "<local synthetic password>"
npm run test:e2e
```

The final checkpoint passed 92 backend tests with 90% coverage, 4 frontend tests,
and 8 Chromium full-stack journeys. Docker builds, health, proxied login, CSP,
axe checks, package builds,
format/lint checks, and dependency audits were also verified. See
[testing](docs/TESTING.md) for exact evidence.

## Security and scope limits

No `.env`, credentials, tokens, private spreadsheets, local databases, or real
financial records belong in the repository. Browser sessions use HttpOnly,
SameSite cookies with CSRF protection; production configuration requires
`Secure`. Rate limiting is process-local and needs a shared
store before horizontal scaling.

This repository publishes source code, not an internet-hosted service. See
[security](docs/SECURITY.md), the [execution state](docs/EXECUTION_STATE.md), and
the [publication checklist](docs/PUBLICATION_CHECKLIST.md) for verified evidence
and deployment gates.

For portfolio preparation, use the [interview guide](docs/INTERVIEW_GUIDE.md),
the [.NET-to-Python study guide](docs/STUDY_GUIDE.md), and the
[final technical audit](docs/TECHNICAL_AUDIT.md).

## Repository map

Original project code and synthetic fixtures are available under the
[MIT License](LICENSE). Third-party packages retain their own licenses, and the
official IBGE municipality snapshot is attributed rather than relicensed. See
[third-party notices](THIRD_PARTY_NOTICES.md) for details.

```text
MunicipalData/
├── backend/              FastAPI package, migrations, and tests
├── frontend/             React application, unit tests, and Playwright suite
├── data/samples/         Reproducible synthetic import fixtures
├── docs/                 Architecture, security, quality, and delivery records
├── .github/workflows/    Continuous integration pipeline
└── docker-compose.yml    PostgreSQL, API, and web application
```

![Municipality list on mobile](docs/screenshots/municipalities-mobile.png)

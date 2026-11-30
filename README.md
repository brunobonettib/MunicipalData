# MunicipalData

MunicipalData is a full-stack portfolio application for importing, validating,
managing, and analyzing municipal financial data. It combines the 295 official
Santa Catarina municipality references from IBGE with clearly identified
synthetic agreements, transfers, amendments, and users.

> MunicipalData is an independent demonstration project. It is not an official
> government system and does not contain real financial transactions.

![Executive dashboard](docs/screenshots/dashboard-desktop.png)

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
docker compose up --build -d
docker compose ps
```

The entrypoint applies migrations, imports the bundled official IBGE catalogue,
and creates the idempotent synthetic financial seed. Create a local administrator
with a password entered through the secure prompt:

```powershell
docker compose exec backend municipaldata-create-user `
  --email admin.local@municipaldata.invalid `
  --name "Local Administrator" `
  --role ADMIN
```

Open:

- Web application: <http://127.0.0.1:8080>
- OpenAPI documentation: <http://127.0.0.1:8000/docs>
- API readiness: <http://127.0.0.1:8000/ready>
- PostgreSQL host port: `55432`

Use `docker compose stop` to stop services. Do not use `down -v` when the database
volume must be retained. Local defaults are development-only; provide strong JWT
and database secrets outside the repository for production-like environments.

## Local development

```powershell
docker compose up -d db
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
  -Uri "http://127.0.0.1:8000/api/v1/auth/login" `
  -ContentType "application/json" -Body $credentials

$headers = @{ Authorization = "Bearer $($session.access_token)" }
Invoke-RestMethod `
  -Uri "http://127.0.0.1:8000/api/v1/municipalities?search=Florianopolis&limit=10" `
  -Headers $headers
```

The complete interactive contract is available in Swagger UI at `/docs`.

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
uv run pytest
uv build
```

From `frontend/`:

```powershell
npm run lint
npm test
npm run build
npm audit --audit-level=high
$env:E2E_ANALYST_PASSWORD = "<local synthetic password>"
$env:E2E_VIEWER_PASSWORD = "<local synthetic password>"
npm run test:e2e
```

The final checkpoint passed 60 backend tests, 4 frontend tests, and 7 Chromium
full-stack journeys. Docker builds, health, proxied login, CSP, package builds,
format/lint checks, and dependency audits were also verified. See
[testing](docs/TESTING.md) for exact evidence.

## Security and scope limits

No `.env`, credentials, tokens, private spreadsheets, local databases, or real
financial records belong in the repository. Browser tokens currently use
`localStorage`; secure same-site cookies or a BFF are preferred for an
internet-facing deployment. Rate limiting is process-local and needs a shared
store before horizontal scaling.

The repository is prepared for publication, but no push, remote resource, or
public deployment was performed. See [security](docs/SECURITY.md) and the
[execution state](docs/EXECUTION_STATE.md).

For portfolio preparation, use the [interview guide](docs/INTERVIEW_GUIDE.md),
the [.NET-to-Python study guide](docs/STUDY_GUIDE.md), and the
[final technical audit](docs/TECHNICAL_AUDIT.md).

## Repository map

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

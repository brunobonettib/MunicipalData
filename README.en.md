# MunicipalData

[Versão em português](README.md)

[![Continuous integration](https://github.com/brunobonettib/MunicipalData/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/brunobonettib/MunicipalData/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

MunicipalData is a full-stack portfolio application that turns inconsistent
municipal-finance spreadsheets into reviewed, traceable, queryable records. It
combines official IBGE municipality reference data with explicitly synthetic
agreements, transfers, amendments, users, and financial examples.

> This is an independent demonstration project, not an official government
> system. It contains no real financial transactions.

## Why this project exists

Public datasets frequently mix changing columns, locale-specific monetary values,
duplicates, malformed workbooks, and incomplete rows. MunicipalData provides one
controlled workflow: validate uploads, classify row-level issues, review staging
data, promote valid records transactionally, and inspect the resulting financial
and audit history.

Its main engineering differentiators are:

- exact `Decimal`/`NUMERIC(16,2)` financial invariants protected by PostgreSQL row locks;
- idempotent, concurrency-safe CSV/XLSX ingestion with bounded resources and no raw-file retention;
- HttpOnly cookie sessions, CSRF protection, Argon2id, RBAC, revocation, and semantic audit events;
- a modular FastAPI monolith plus React/TypeScript UI and reproducible non-root containers;
- real PostgreSQL integration tests, browser journeys, accessibility checks, and dependency audits.

## Screenshots

| Authentication | Executive dashboard |
| --- | --- |
| ![Secure login](docs/screenshots/login-desktop.png) | ![Executive dashboard](docs/screenshots/dashboard-desktop.png) |
| Agreements | Import review |
| ![Agreement management](docs/screenshots/agreements-desktop.png) | ![Spreadsheet import](docs/screenshots/imports-desktop.png) |
| Administrative audit | Responsive search |
| ![Audit trail](docs/screenshots/audit-desktop.png) | ![Municipalities on mobile](docs/screenshots/municipalities-mobile.png) |

## Stack and architecture

The browser-facing Nginx service proxies a React 19/TypeScript 6 SPA to a Python
3.13/FastAPI modular monolith. Application services separate HTTP contracts,
domain rules, ETL, and SQLAlchemy persistence. PostgreSQL 18 holds operational,
staging, revocation, and audit data; Alembic owns schema evolution.

See the [architecture](docs/ARCHITECTURE.md), [decisions](docs/DECISIONS.md), and
[data dictionary](docs/DATA_DICTIONARY.md).

## Quick start

Requirements: Docker Desktop with Compose v2.

```powershell
git clone https://github.com/brunobonettib/MunicipalData.git
Set-Location MunicipalData
Copy-Item .env.example .env
# Generate independent random values and replace both required placeholders.
$bytes = [byte[]]::new(32)
[Security.Cryptography.RandomNumberGenerator]::Fill($bytes)
[Convert]::ToHexString($bytes)
docker compose up --build -d
docker compose ps
```

Open <http://127.0.0.1:8080>. Migrations and the bundled 295-record IBGE
catalogue are applied at startup. Demo data is opt-in: set
`MUNICIPALDATA_RUN_DEMO_SEED=true` before the first startup. Create an admin with:

```powershell
docker compose exec backend municipaldata-create-user `
  --email admin.local@municipaldata.invalid `
  --name "Local Administrator" `
  --role ADMIN
```

The command requests the password securely. Default Compose exposure is limited
to the loopback web port; the documented debug override exposes API/PostgreSQL on
loopback for local development. Never commit `.env`.

## Verification and documentation

The validated baseline is 92 backend tests at 90% coverage, 4 component tests,
and 8 Chromium full-stack journeys, including concurrency on real PostgreSQL,
RBAC, revocation, ETL replay, responsive behavior, and axe accessibility checks.
Exact commands and current evidence live in [testing](docs/TESTING.md).

Additional references: [security](docs/SECURITY.md), [roadmap](docs/ROADMAP.md),
[technical audit](docs/TECHNICAL_AUDIT.md), [interview guide](docs/INTERVIEW_GUIDE.md),
and [execution state](docs/EXECUTION_STATE.md).

## License and data provenance

Original source code and synthetic fixtures are licensed under the
[MIT License](LICENSE). Dependencies retain their own licenses. The official IBGE
municipality snapshot is attributed and is not relicensed by this project; see
[third-party notices](THIRD_PARTY_NOTICES.md).

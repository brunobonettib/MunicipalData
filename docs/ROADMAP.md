# MunicipalData roadmap

Status legend: `[x]` complete, `[ ]` pending.

## Phase 1 — Foundation

- [x] Inspect the existing workspace and Git repository.
- [x] Configure project metadata and ignore rules.
- [x] Configure Ruff and Pytest.
- [x] Create the FastAPI application and `GET /health`.
- [x] Add the first automated endpoint test.
- [x] Complete test and quality verification.
- [x] Document local execution.

## Phase 2 — Backend fundamentals

- [x] Organize routes with `APIRouter`.
- [x] Define Pydantic schemas and consistent errors.
- [x] Introduce dependency injection where concrete dependencies exist.
- [x] Implement municipality endpoints without persistence.

## Phase 3 — Database

- [x] Add PostgreSQL 18 with Docker Compose and a persistent volume.
- [x] Load settings from environment variables.
- [x] Configure SQLAlchemy 2.x sessions and transaction boundaries.
- [x] Configure versioned Alembic migrations.
- [x] Persist municipalities with constraints and indexes.
- [x] Add search, filters, sorting, and accent-insensitive matching.
- [x] Add `/ready` database dependency verification.
- [x] Import all 295 SC municipalities from the public IBGE API idempotently.
- [x] Validate migrations and repositories against PostgreSQL.

## Phase 4 — Data engineering

- [x] Add safe CSV and XLSX extraction with Pandas and OpenPyXL.
- [x] Detect layouts and normalize columns, dates, text, and Brazilian money.
- [x] Classify valid, invalid, and duplicate records.
- [x] Reject formula-like content without evaluating spreadsheet formulas.
- [x] Generate reproducible synthetic CSV and XLSX samples and safe error reports.
- [x] Validate identical classification across CSV and XLSX.

## Phase 5 — ETL pipeline

- [x] Implement controlled file uploads and import processing.
- [x] Add deduplication, idempotency, transactions, and error reports.

## Phase 6 — Financial domain

- [x] Model agencies, agreements, transfers, and amendments.
- [x] Add consolidated queries, indicators, and reports.

## Phase 7 — Security and audit

- [ ] Add authentication, RBAC, audit trails, and structured logging.
- [ ] Add security-focused tests and data-protection review.

## Phase 8 — Frontend

- [ ] Create the React, TypeScript, Vite, and Tailwind application.
- [ ] Implement administrative workflows and dashboards.

## Phase 9 — Professional delivery

- [ ] Complete Docker Compose and GitHub Actions.
- [ ] Complete architecture, data-model, usage, quality, and security docs.
- [ ] Prepare the repository for publication after explicit approval.

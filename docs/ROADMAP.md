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

- [ ] Add PostgreSQL with Docker Compose.
- [ ] Configure SQLAlchemy 2.x sessions and models.
- [ ] Configure Alembic migrations.
- [ ] Persist municipalities with constraints and indexes.

## Phase 4 — Data engineering

- [ ] Add CSV and XLSX processing when import work begins.
- [ ] Normalize, clean, convert, and validate synthetic sample data.

## Phase 5 — ETL pipeline

- [ ] Implement controlled file uploads and import processing.
- [ ] Add deduplication, idempotency, transactions, and error reports.

## Phase 6 — Financial domain

- [ ] Model agencies, agreements, transfers, and amendments.
- [ ] Add consolidated queries, indicators, and reports.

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

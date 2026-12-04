# Changelog

All notable project changes are recorded here. Dates use ISO 8601.

## 2026-12-04

### Publication preparation

- Added the MIT license, dependency and IBGE data notices, and versioned both
  application packages as `1.0.0`.
- Added an English README, expanded the Portuguese presentation, and generated
  six real desktop/mobile screenshots through the validated E2E suite.
- Reviewed one synthetic Gitleaks fixture finding; the complete 14-commit history
  then reported no leaks.

### Verified

- Repeated 92 backend tests at 90% coverage on isolated PostgreSQL 18, including
  concurrent financial, import, promotion, and final-admin transactions.
- Repeated Ruff, Alembic drift, package, dependency audit, frontend quality/build,
  4 Vitest tests, and 8 Chromium journeys; rebuilt both pinned images.
- Published the full history to the public GitHub repository; hosted CI run
  `47366883096` passed every backend, frontend, and E2E job before `v1.0.0`.

## 2026-12-03

### Security and correctness

- Serialized all financial capacity mutations with PostgreSQL row locks and
  centralized aggregate invariants.
- Made import upload/promotion concurrency-safe with advisory locks and
  conflict-safe inserts.
- Added exact amendment field constraints, bounded money/text normalization,
  malformed workbook/resource limits, and idempotent reference upserts.
- Replaced browser `localStorage` bearer persistence with HttpOnly cookie sessions,
  CSRF protection, and database-backed revocation.
- Moved semantic audit events into the domain transaction and protected the final
  active ADMIN under concurrency.
- Bounded login-rate state and restricted forwarded-IP trust to proxy networks.

### Delivery and frontend

- Made the demonstration seed explicit and insert-once through a durable marker.
- Restricted default Compose exposure to the loopback frontend; added an explicit
  debug override and required external secrets.
- Pinned container images and CI actions; added Dependabot and coverage gates.
- Added exact browser money formatting, supported edit flows, accessible mobile
  navigation, keyboard-scrollable tables, and corrected color contrast.
- Aligned Nginx/application upload limits and JSON 413 responses.

### Verified

- 92 backend tests passed on a fresh PostgreSQL database with 90% coverage and all
  critical-module thresholds passing.
- Prettier, ESLint, 4 Vitest tests, TypeScript/Vite build, 8 Chromium journeys,
  and axe WCAG A/AA serious-violation checks passed.
- Alembic drift, Python package build, pinned container build, health/bindings,
  proxy upload boundaries, and seed/reference idempotency passed.
- `pip-audit` and `npm audit --audit-level=high` found no known vulnerabilities.

## 2026-11-30

### Added

- Validated 295-row official IBGE JSON snapshot and explicit bundled/remote import modes.
- Snapshot export maintenance command and full-catalogue validation test.
- Multi-stage non-root backend and frontend Docker images.
- Integrated Compose startup with migrations, offline reference import, idempotent
  synthetic seed, health checks, private network, and persistent PostgreSQL volume.
- Nginx SPA routing, API proxy, compression, caching, and security headers.
- GitHub Actions backend, frontend, PostgreSQL, package, audit, and Chromium jobs.
- Seven Playwright full-stack tests covering analyst, viewer, admin, audit,
  revocation, data, financial, report, and responsive journeys.
- Generated and visually inspected desktop and mobile portfolio screenshots.
- Complete delivery, architecture, testing, security, and reproducibility docs.
- Interview preparation, chronological .NET-to-Python study, and final audit guides.

### Changed

- Expanded production configuration validation to reject short and additional
  development-style JWT secrets.
- Scoped integration test data/counts so tests coexist with a populated developer database.
- Restricted Vitest discovery to frontend component tests.
- Updated root and package readmes for full-stack Docker and local workflows.
- Batched import-promotion lookups to remove municipality/agency/agreement N+1 queries.

### Verified

- 60 backend tests, 4 frontend tests, and 7 Chromium journeys passed.
- Ruff, ESLint, TypeScript/Vite build, Python package build, and npm audit passed.
- Both images built and all three Compose services reached healthy status.
- Nginx proxying, login, readiness, CSP, official catalogue load, and demo seed passed.

## 2026-11-27

### Added

- Initial FastAPI application and `GET /health` endpoint.
- Automated health endpoint test with Pytest.
- Ruff and Pytest development configuration.
- Root and backend documentation.
- Permanent agent guidance, roadmap, and architecture records.
- Versioned municipality CRUD endpoints with pagination.
- Pydantic municipality, health, and standard error contracts.
- Municipality service and temporary thread-safe in-memory repository.
- FastAPI dependency provider with isolated test overrides.
- Application, validation, and framework HTTP exception handlers.
- Endpoint tests for municipality success, conflict, not-found, validation, and
  deletion behavior.
- PostgreSQL 18 Docker Compose service with persistent storage and health check.
- SQLAlchemy session management, durable municipality repository, and constraints.
- Two Alembic migrations for municipalities and accent-insensitive search.
- `/ready` database dependency endpoint.
- Idempotent importer for all 295 official IBGE SC municipality records.
- PostgreSQL integration tests and migration lifecycle validation.
- Pandas/OpenPyXL CSV and XLSX extraction with canonical layout detection.
- Brazilian monetary and multi-format date normalization.
- Row validation, business-key deduplication, and safe issue report generation.
- Reproducible synthetic CSV/XLSX agreement samples with intentional defects.
- Transactional CSV/XLSX upload API with configurable byte and row limits.
- Durable import history, normalized staging rows, and validation issue records.
- SHA-256 upload idempotency plus import list, detail, preview, and CSV report APIs.
- PostgreSQL integration coverage for upload success, audited failure, rollback,
  idempotency, previews, and reports.
- Financial domain tables and APIs for agencies, agreements, transfers, and
  amendments with exact `NUMERIC(16,2)` amounts.
- Agreement history, multidimensional filters, consolidated dashboard indicators,
  and downloadable financial summary.
- Idempotent promotion of accepted import rows into agreements.
- Deterministic, idempotent synthetic seed with 5 agencies, 20 agreements,
  40 transfers, and 5 amendments.
- Persistent users and ADMIN, ANALYST, and VIEWER access roles.
- Argon2id password hashing, expiring JWT authentication, server-side logout, and
  backend RBAC enforcement across domain routes.
- User administration and filtered audit-event APIs.
- Structured request logs, request IDs, restrictive CORS, and login rate limiting.
- Safe interactive command for local user creation and password rotation.
- Responsive React/TypeScript/Vite administration interface with MunicipalData
  visual identity and permission-aware navigation.
- Executive dashboard with live indicators and Recharts visualizations.
- Operational pages for municipalities, agencies, agreements, transfers,
  amendments, imports, reports, users, audit, and settings.
- Accessible Radix dialogs, complete forms, pagination, filters, loading/error/
  empty states, CSV downloads, and route-level code splitting.
- Vitest authentication/presentation tests and zero-vulnerability npm audit.

### Changed

- Replaced placeholder package metadata and removed a personal e-mail address.
- Expanded ignore rules for generated, local, and sensitive files.
- Moved the health endpoint into an `APIRouter` module.
- Introduced an application factory in the FastAPI entry point.
- Replaced runtime in-memory storage with request-scoped PostgreSQL persistence.
- Added municipality search, region filter, and configurable sorting.

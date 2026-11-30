# MunicipalData study guide: .NET to professional Python

Audience: a mid-level .NET developer with Python fundamentals. Follow the order
below because each stage builds the vocabulary needed for the next. Study by
reading code, running focused commands, and explaining differences from .NET.

## Stage 1 — Python project and language model

### Learn

- `pyproject.toml`, packages, `src` layout, virtual environments, and `uv`.
- Modules versus namespaces, imports, `__init__.py`, and entry points.
- Type hints, unions, generics, protocols, dataclasses, and `Decimal`.
- Context managers, iterators/generators, comprehensions, exceptions, and UTC.

### Project files

- `backend/pyproject.toml`
- `backend/src/municipaldata/models/municipality.py`
- `backend/src/municipaldata/scripts/*.py`

### .NET bridge

- `pyproject.toml` combines roles familiar from `.csproj`, NuGet metadata, and tool
  configuration, while `uv.lock` resembles a fully resolved lock file.
- Type hints support analysis but are not CLR runtime enforcement.
- Python `Decimal` is the financial counterpart of C# `decimal`, not `double`.
- A context manager (`with`) often fills the deterministic-lifetime role of `using`.

### Practice

Run `uv sync --dev`, inspect the installed console scripts, and trace
`municipaldata-seed-demo` from entry point to database transaction.

## Stage 2 — Pydantic and HTTP contracts

### Learn

- Pydantic models, `Field`, validators, strict extra-field behavior, serialization.
- FastAPI routers, path/query/body binding, response models, status codes, OpenAPI.
- Central application exceptions and handlers.

### Project files

- `backend/src/municipaldata/schemas/`
- `backend/src/municipaldata/api/routes/municipalities.py`
- `backend/src/municipaldata/core/exceptions.py`
- `backend/src/municipaldata/core/exception_handlers.py`

### .NET bridge

Pydantic models resemble request/response DTOs plus DataAnnotations/custom model
validation. FastAPI response models add an explicit outgoing-contract check similar
to typed ASP.NET results, while exception handlers resemble centralized middleware.

### Practice

Cause a validation error in Swagger UI, locate its handler, and explain why the
submitted input is omitted from the response.

## Stage 3 — Dependency composition and modular monolith

### Learn

- FastAPI `Depends`, callable providers, request scope, and test overrides.
- Router/service/repository boundaries and when an abstraction is justified.
- Application factory and middleware ordering.

### Project files

- `backend/src/municipaldata/api/dependencies.py`
- `backend/src/municipaldata/api/router.py`
- `backend/src/municipaldata/main.py`
- `backend/tests/conftest.py`

### .NET bridge

`Depends` covers common DI use cases but is not the built-in ASP.NET container.
Providers are ordinary typed callables. Test overrides are analogous to replacing
registrations in a `WebApplicationFactory` test host.

### Practice

Trace one municipality GET from route to service to repository. Then trace how the
unit test swaps the repository without changing application code.

## Stage 4 — SQLAlchemy 2 and PostgreSQL

### Learn

- Declarative mappings, `Mapped`, relationships, eager loading, and Core `select`.
- Session identity map, `flush`, `commit`, rollback, and transaction boundaries.
- Database constraints versus application validation.
- PostgreSQL UUID, `NUMERIC`, JSON, indexes, and `unaccent`.

### Project files

- `backend/src/municipaldata/database/models/`
- `backend/src/municipaldata/database/session.py`
- `backend/src/municipaldata/repositories/municipality.py`
- `backend/src/municipaldata/services/financial.py`

### .NET bridge

The Session is closest to EF Core `DbContext`, but SQLAlchemy makes loading and
query composition especially explicit. `selectinload` is comparable to deliberate
relationship loading that avoids N+1 without producing a huge joined result.

### Practice

Use SQL logging temporarily in a local session, compare an agreement list with and
without `selectinload`, and explain the number and shape of queries.

## Stage 5 — Alembic and schema evolution

### Learn

- Revision graph, upgrade/downgrade functions, naming conventions, data seeding.
- Why application model changes and migration changes are separate artifacts.
- Forward-only production thinking despite local downgrade verification.

### Project files

- `backend/alembic/env.py`
- `backend/alembic/versions/`
- `backend/src/municipaldata/database/base.py`

### .NET bridge

Alembic revisions play the role of EF Core migrations, but review of generated or
handwritten operations is equally essential. Role seed data is versioned with the
schema because authorization depends on it.

### Practice

Create an isolated database, run upgrade, downgrade one revision, and re-upgrade.
Inspect constraints in PostgreSQL rather than trusting only ORM metadata.

## Stage 6 — Data engineering with Pandas and OpenPyXL

### Learn

- DataFrame extraction versus domain validation.
- Object dtype, locale-aware parsing, Unicode/text normalization, date formats.
- XLSX structure, formula handling, row limits, and CSV injection.
- Immutable processing results and issue classification.

### Project files

- `backend/src/municipaldata/etl/readers.py`
- `backend/src/municipaldata/etl/normalization.py`
- `backend/src/municipaldata/etl/processor.py`
- `backend/src/municipaldata/etl/reporting.py`
- `backend/tests/test_etl_*.py`

### .NET bridge

Pandas is not a repository or domain layer; it is a column-oriented extraction
tool. Keep its permissive/dynamic values at the boundary, then convert to typed
domain records—similar to isolating an Excel/CSV SDK behind an ingestion adapter.

### Practice

Add one malformed synthetic row to a temporary sample and predict its issue code
before running the processor test.

## Stage 7 — Idempotency and transactional ETL

### Learn

- Content hashes, business keys, staging tables, partial quality versus atomic write.
- Deduplication versus idempotency versus uniqueness.
- Batch reference loading and avoiding N+1 queries.
- Failure audit without retaining untrusted source bytes.

### Project files

- `backend/src/municipaldata/services/file_import.py`
- `backend/src/municipaldata/database/models/file_import.py`
- `backend/tests/integration/test_file_import_postgres.py`

### .NET bridge

Think of the staging/promotion boundary as a transactionally persisted import job,
not a controller loop calling `SaveChanges` per row. SHA-256 acts like an
idempotency key derived from content; database business keys remain the final guard.

### Practice

Upload the same file twice, compare IDs, promote twice, and explain each counter.
Then inspect why the service batches municipality/agency/agreement lookups.

## Stage 8 — Financial domain modeling

### Learn

- Invariants, aggregate relationships, lifecycle status, and semantic totals.
- Why planned/agreed/committed/effective/paid are not interchangeable.
- Precision, rounding boundaries, and query-side aggregation.

### Project files

- `backend/src/municipaldata/schemas/financial.py`
- `backend/src/municipaldata/services/financial.py`
- `backend/src/municipaldata/database/models/financial.py`
- `backend/tests/integration/test_financial_postgres.py`

### Practice

Manually calculate one seeded agreement’s effective and paid values, compare them
with the API, and identify which statuses enter each sum.

## Stage 9 — Authentication, RBAC, and audit

### Learn

- Password hashing versus encryption, Argon2id parameters, JWT claims and expiry.
- Token version revocation, authentication versus authorization, least privilege.
- CORS versus CSRF, XSS/token storage, request IDs, safe audit metadata.
- Rate-limiting scope and horizontal deployment implications.

### Project files

- `backend/src/municipaldata/services/security.py`
- `backend/src/municipaldata/api/routes/security.py`
- `backend/src/municipaldata/core/rate_limit.py`
- `backend/src/municipaldata/main.py`
- `docs/SECURITY.md`

### .NET bridge

Compare FastAPI role dependencies with ASP.NET authorization policies. The JWT
version check is a database-backed security-stamp pattern: tokens remain stateless,
but every request can reject an older account version.

### Practice

Login, save a token, logout, and call `/auth/me` with the saved token. Explain why
signature validity alone is insufficient.

## Stage 10 — React client and API state

### Learn

- TypeScript boundary types, React context, TanStack Query, mutations/invalidation.
- Protected routes, role-aware UX, lazy route chunks, accessible dialogs.
- Loading, empty, error, success, and responsive states.

### Project files

- `frontend/src/auth/AuthProvider.tsx`
- `frontend/src/lib/api.ts`
- `frontend/src/App.tsx`
- `frontend/src/components/`
- `frontend/src/pages/`

### .NET bridge

TanStack Query is a client-side server-state cache, not an equivalent to EF or a
global domain store. React context is intentionally limited to session identity.

### Practice

Trace agreement creation from form event to API request to query invalidation and
dashboard refresh. Verify the backend, not the route guard, rejects a VIEWER write.

## Stage 11 — Testing pyramid and real integration

### Learn

- Pytest fixtures, parametrization, dependency overrides, and transaction cleanup.
- TestClient versus PostgreSQL integration versus Playwright E2E.
- Vitest/Testing Library queries and accessibility-oriented selectors.
- Deterministic synthetic data and test isolation in a populated database.

### Project files

- `backend/tests/`
- `frontend/src/*.test.tsx`
- `frontend/e2e/municipaldata.spec.ts`
- `docs/TESTING.md`

### .NET bridge

Map Pytest fixtures to xUnit fixtures/custom factories and Playwright usage directly
to Playwright for .NET. The important distinction is boundary fidelity, not syntax.

### Practice

Run one test from each layer and state exactly which real components it exercises
and which ones it replaces.

## Stage 12 — Containers, CI, and operational readiness

### Learn

- Multi-stage builds, non-root runtime, immutable layers, health versus readiness.
- Compose dependency health, volumes, networks, and environment configuration.
- CI services, locked installs, ephemeral identities, and failure artifacts.
- CSP, reverse proxying, SPA fallback, and cache headers.

### Project files

- `backend/Dockerfile`, `frontend/Dockerfile`
- `backend/docker-entrypoint.sh`, `frontend/nginx.conf`
- `docker-compose.yml`, `.env.example`
- `.github/workflows/ci.yml`

### Practice

Build from an empty cache, explain each layer, inspect container users and health,
then trace the CI E2E job from empty PostgreSQL to Chromium.

## Recommended eight-week sequence

| Week | Focus | Deliverable |
| --- | --- | --- |
| 1 | Python packaging, typing, Pydantic | Explain one endpoint without .NET terms |
| 2 | FastAPI composition and errors | Add a small validated query filter |
| 3 | SQLAlchemy and PostgreSQL | Explain session/flush/commit and eager loading |
| 4 | ETL and exact data types | Diagnose a synthetic import issue |
| 5 | Transactions and idempotency | Demonstrate retry and rollback behavior |
| 6 | Security and audit | Demonstrate token revocation and RBAC |
| 7 | React integration and Playwright | Trace one full mutation from UI to DB |
| 8 | Docker, CI, architecture interview | Deliver the 90-second and 10-minute versions |

## Mastery checklist

You are ready to present the project when you can:

- Explain why `flush()` is not `commit()`.
- Identify every boundary where untrusted input is validated.
- Distinguish deduplication, idempotency, and uniqueness.
- Show that no monetary calculation uses `float`.
- Predict which SQL queries a paginated relationship list performs.
- Explain why frontend permissions are not security.
- Demonstrate an expired/revoked token failure.
- Describe what Compose health ordering guarantees—and what it does not.
- State the known limitations without weakening the project’s value.
- Propose production evolution in risk/value order rather than adding buzzwords.

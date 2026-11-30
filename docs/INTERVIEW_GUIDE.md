# MunicipalData interview guide

This guide helps present MunicipalData as an engineering case study. Prefer a
clear problem–decision–evidence narrative over listing libraries.

## 90-second introduction

“MunicipalData is an independent full-stack portfolio application for processing
municipal financial data. The business problem is that spreadsheet-based public
data often arrives with inconsistent columns, Brazilian money/date formats,
duplicates, and incomplete rows. I built a Python 3.13/FastAPI modular monolith
that safely classifies CSV/XLSX records, stages valid rows transactionally, reports
issues, and promotes accepted data idempotently into a PostgreSQL financial model.

The application separates HTTP contracts, business rules, persistence, and ETL.
It uses `Decimal`/`NUMERIC`, JWT with database-backed revocation, Argon2id, RBAC,
and audit events. A React/TypeScript interface provides operational workflows and
dashboards. The stack runs reproducibly in non-root containers and is validated by
60 backend tests, 4 frontend tests, and full Chromium journeys against real
PostgreSQL. Official data is limited to the 295 IBGE municipality references; all
financial data is explicitly synthetic.”

## Business problem and value

- **Input risk:** spreadsheets vary by layout, locale, quality, and duplication.
- **Financial risk:** binary floats and mixed amount semantics cause incorrect totals.
- **Operational risk:** retries can duplicate records; raw files may expose data.
- **Governance risk:** without roles and audit, mutations lack accountability.
- **Solution:** bounded ingestion, canonical normalization, deterministic
  classification, immutable content identity, explicit promotion, exact money,
  lifecycle history, RBAC, and auditability.

## Why Python

Python offered strong data-processing libraries, concise typed application code,
and a mature API ecosystem. The choice was use-case driven: Pandas/OpenPyXL for
tabular extraction, Pydantic for boundary validation, SQLAlchemy for explicit
persistence, and FastAPI for typed OpenAPI contracts.

Compared with C#/.NET:

- Type hints plus Pyright/mypy-style tooling are gradual rather than CLR-enforced.
- `Decimal` maps conceptually to .NET `decimal`; both avoid IEEE-754 money errors.
- Pydantic models resemble validated request DTOs plus model binding.
- FastAPI dependencies resemble scoped service composition/middleware, without a
  full DI container.
- SQLAlchemy sessions resemble an EF Core `DbContext`, but flush/commit boundaries
  and loading strategies are deliberately explicit.

## Why FastAPI

- Pydantic request/response contracts produce OpenAPI automatically.
- `Depends` makes authorization and session boundaries visible and testable.
- Exception handlers centralize a stable error envelope.
- ASGI middleware supports request IDs, timing, headers, and audit context.

Trade-off: FastAPI does not provide all conventions of ASP.NET Core out of the
box. The project explicitly defines transaction, error, security, and module
conventions instead of relying on framework magic.

Relevant files:

- `backend/src/municipaldata/main.py`
- `backend/src/municipaldata/api/router.py`
- `backend/src/municipaldata/api/dependencies.py`
- `backend/src/municipaldata/core/exception_handlers.py`

## Architecture choice

The modular monolith is one backend deployable with explicit internal boundaries.
Microservices would add network failure, distributed transactions, deployment,
and observability costs without an independent scaling or ownership need.

Request flow:

```text
HTTP -> Pydantic schema -> route -> application service -> repository/ORM -> PostgreSQL
```

The React build is separate because browser delivery and backend execution have
different lifecycles, but business authorization remains in the API.

## PostgreSQL model

- UUID internal keys prevent business identifiers from becoming persistence keys.
- Unique constraints encode IBGE codes and financial business keys.
- Foreign keys express municipality–agreement–transfer/amendment relationships.
- `NUMERIC(16,2)` preserves exact amounts.
- Status checks and non-negative constraints defend invariants below the API.
- `unaccent` enables case/accent-insensitive Portuguese municipality search.
- Alembic versions every structural change and is exercised through upgrade,
  downgrade, and re-upgrade validation.

Be ready to draw the ER model from `docs/ARCHITECTURE.md` and explain why database
constraints complement, rather than replace, Pydantic/service validation.

## SQLAlchemy and transactions

One request receives one `Session`. The dependency commits after a successful
route and rolls back on exceptions. Services call `flush()` when they need IDs or
constraint feedback but do not own the ordinary request commit.

Important distinctions:

- `flush` synchronizes changes inside the current transaction.
- `commit` makes them durable.
- `rollback` restores the transaction after failure.
- `selectinload` prevents relationship N+1 queries in paginated financial lists.
- Import promotion batches reference lookups rather than querying per row.

## ETL pipeline

```text
bytes -> size/type checks -> safe CSV/XLSX extraction -> layout mapping
      -> text/date/money normalization -> row validation -> deduplication
      -> staging + issues -> preview/report -> explicit promotion
```

Pandas reads tabular values as objects so identifiers and numbers are not silently
coerced. OpenPyXL loads workbook formulas as inert content. Money goes from text
directly to `Decimal`. Invalid rows are not partially persisted.

## Deduplication versus idempotency

These solve different problems:

- **Deduplication:** within a file, repeated normalized business keys are classified
  as duplicates and the first valid occurrence wins.
- **Import idempotency:** SHA-256 identifies identical file content and returns the
  immutable prior result on retry.
- **Promotion idempotency:** existing financial business keys are counted rather
  than recreated.
- **Seed idempotency:** stable keys allow repeatable local startup.

## Monetary precision and accounting semantics

Never say “the dashboard sums all values.” Planned, agreed, committed, effective,
scheduled, and paid are distinct. Effective value is the agreed base plus value
amendments. Only `PAID` transfers contribute to paid totals; cancelled transfers
do not consume active allocation. Capacity cannot exceed effective value.

The rules are demonstration assumptions, not claims about official regulation.

## Authentication, authorization, and audit

- Argon2id hashes passwords.
- JWTs expire and include a token version.
- Every protected request reloads the active user and role.
- Logout/password rotation/deactivation increments the version, revoking old JWTs.
- VIEWER reads, ANALYST manages domain/import data, ADMIN manages users/audit.
- Frontend hiding is UX only; FastAPI dependencies enforce the boundary.
- Middleware records successful mutations with request ID and safe metadata.

Known trade-offs: `localStorage` should become secure cookies/BFF for public
deployment; rate limiting needs shared storage for multiple replicas.

## Testing strategy

- Unit tests isolate parsing, normalization, validation, and formatting.
- API tests verify HTTP contracts and expected errors.
- PostgreSQL integration tests cover dialect constraints, transactions, rollback,
  idempotency, financial invariants, and security.
- Vitest checks critical frontend behavior.
- Playwright drives the real UI/API/database for analyst, viewer, and admin flows.
- Docker/HTTP checks prove the assembled runtime, not only source correctness.

Avoid claiming CI ran remotely: the workflow is ready and locally reproduced, but
no push was authorized.

## Key trade-offs to discuss

| Decision | Benefit | Cost / evolution |
| --- | --- | --- |
| Modular monolith | Simple transactions and deployment | Split only with real ownership/scaling need |
| No raw upload retention | Smaller security/storage footprint | Cannot reprocess without re-upload |
| SHA-256 content identity | Deterministic retries | Semantically equal but byte-different files are new imports |
| JWT token version | Stateless tokens with immediate global revoke | Logout revokes all sessions for that user |
| Bundled IBGE snapshot | Offline reproducibility | Requires explicit reviewed refresh |
| PostgreSQL-only tests | High behavioral fidelity | Heavier than SQLite unit setup |

## Suggested live demonstration

1. Show Compose health and the independent-project disclaimer.
2. Login as ANALYST and search “Florianopolis” to demonstrate `unaccent`.
3. Create an agreement and a paid transfer; show exact dashboard totals.
4. Upload the mixed sample; open preview and issue report; re-upload it.
5. Login as VIEWER and show missing write actions plus backend `403` evidence.
6. Login as ADMIN; show users and audit request IDs; logout and explain revocation.
7. Open tests and architecture docs, not only the UI.

## Questions you should be ready to answer

**Why not microservices?** No independent scaling, ownership, or availability
boundary justified distributed complexity.

**Why not SQLite in tests?** PostgreSQL `NUMERIC`, constraints, `unaccent`, JSON,
transactions, and query semantics are part of the behavior being tested.

**What happens on a half-valid spreadsheet?** All rows are classified; valid rows
and issues stage atomically. Nothing is promoted until an explicit action.

**How do retries avoid duplicates?** Content hash at import, business keys at
promotion, unique constraints at storage, and stable keys in the seed.

**How is concurrent duplication handled?** Pre-checks improve errors, while unique
database constraints remain the final authority; one conflicting transaction fails
and rolls back.

**What would you change first for production?** Secure-cookie/BFF auth, shared
throttling, managed secrets, TLS, observability, backups/restoration, SBOM/container
scanning, and an explicit data/privacy policy.

## Evidence map

- Architecture: `docs/ARCHITECTURE.md`
- Decisions/trade-offs: `docs/DECISIONS.md`
- Schema: `backend/alembic/versions/`, `docs/DATA_DICTIONARY.md`
- ETL: `backend/src/municipaldata/etl/`
- Transactions/imports: `backend/src/municipaldata/services/file_import.py`
- Financial rules: `backend/src/municipaldata/services/financial.py`
- Security/audit: `backend/src/municipaldata/services/security.py`, `main.py`
- Frontend state: `frontend/src/auth/`, `frontend/src/lib/api.ts`
- E2E: `frontend/e2e/municipaldata.spec.ts`
- Delivery: `docker-compose.yml`, `.github/workflows/ci.yml`

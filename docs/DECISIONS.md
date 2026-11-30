# Technical decisions

This document summarizes decisions that materially affect the system. It is
intended to support maintenance and technical interview discussions.

## D-001 — Modular monolith

**Status:** Accepted

MunicipalData is one deployable application with explicit backend modules and a
separate frontend build. The current domain and team size do not justify the
deployment, consistency, and observability costs of microservices.

## D-002 — Python `src` layout and uv

**Status:** Accepted

Backend code is installed from `backend/src`, and `uv` owns dependency resolution
and the reproducible lockfile. This prevents accidental imports from the working
directory and keeps developer and CI environments aligned.

## D-003 — Versioned domain API

**Status:** Accepted

Business endpoints use `/api/v1`. Operational endpoints such as `/health` and
`/ready` are unversioned because they describe the running process rather than a
business contract.

## D-004 — Decimal money and UTC timestamps

**Status:** Accepted

Money is represented by `Decimal` in Python and fixed-precision `NUMERIC` in
PostgreSQL. Audit and persistence timestamps are timezone-aware UTC values.

## D-005 — Demonstration data boundary

**Status:** Accepted

Official public municipality reference data may coexist with clearly labelled
synthetic financial data. Synthetic records must never be presented as actual
government transactions.

## D-006 — PostgreSQL-only durable persistence

**Status:** Accepted

PostgreSQL is used in development, integration tests, and deployment. SQLite is
not used as a behavioral substitute because constraints, `unaccent`, transaction
semantics, and types are PostgreSQL-specific. The local host port defaults to
`55432` to avoid collisions with an existing PostgreSQL installation.

## D-007 — Official municipality upsert

**Status:** Accepted

The public IBGE Localidades API is fetched by an explicit maintenance command,
validated for 295 unique SC codes, and upserted transactionally. External network
access is not required during ordinary API requests.

## D-008 — Parse money before DataFrame inference

**Status:** Accepted

Tabular values are read as objects and monetary strings are converted directly to
`Decimal`. They never pass through binary floating point. CSV/XLSX rows share one
canonical normalization and validation pipeline so format differences cannot
produce different classifications.

## D-009 — Whole-row classification before persistence

**Status:** Accepted

Phase 4 produces an immutable result with valid rows, invalid issues, and
duplicates. No invalid row is silently coerced or persisted. Phase 5 uses an
explicit all-or-nothing critical transaction while retaining row-level validation
reports before persistence.

## D-010 — Content-addressed imports without raw retention

**Status:** Accepted

Imports are identified by a unique SHA-256 content hash. Normalized valid rows,
issues, counters, and source metadata are retained, while the untrusted raw file
is not. This gives deterministic retries and operational traceability with a
smaller sensitive-data and storage footprint.

## D-011 — Separate financial amount semantics

**Status:** Accepted

Planned, agreed, committed, scheduled, and paid amounts are separate columns or
aggregates. Effective value is agreed value plus signed value amendments. The
dashboard never adds different semantic categories into one total, and active
transfer allocation cannot exceed effective agreement value. These are explicit
demonstration assumptions, not official public-administration regulations.

## D-012 — Financial records are archived by status

**Status:** Accepted

Financial APIs update lifecycle status instead of exposing hard-delete endpoints.
This preserves traceability and avoids removing transfers or amendments through
ordinary administrative actions. Test cleanup remains isolated to synthetic test
business keys.

## D-013 — Stateless access tokens with database-backed revocation

**Status:** Accepted

The API uses expiring HS256 access tokens and reloads the user on each request.
`token_version` provides immediate account-wide revocation on logout, password
rotation, or deactivation without storing tokens. The signing secret must be
provided outside the repository in production.

## D-014 — Backend RBAC with immutable role codes

**Status:** Accepted

ADMIN, ANALYST, and VIEWER are seeded by migration and enforced through FastAPI
dependencies. Frontend visibility is only a usability aid and never the security
boundary. Ordinary financial deletion is unavailable, preserving auditability.

## D-015 — Server state belongs to TanStack Query

**Status:** Accepted

Operational data is never duplicated as frontend fixtures. TanStack Query loads,
caches, and invalidates API state; React context is limited to authentication.
Route modules are lazy-loaded to keep the initial administration shell smaller.

## D-016 — Local-only Sites workflow

**Status:** Accepted

The Sites skill was applied in local-only mode because publication is explicitly
prohibited. No Site was registered or deployed. Vite remains the source of truth
and Phase 9 packages the same build in Docker.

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
semantics, and types are PostgreSQL-specific. PostgreSQL is internal in the
default Compose topology; the explicit debug override binds it to loopback port
`55432` to avoid collisions with an existing installation.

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

## D-017 — Validated offline reference snapshot

**Status:** Accepted

The repository carries a small, validated snapshot of the 295 public IBGE Santa
Catarina municipality records. Compose and CI use it so reproducibility does not
depend on external uptime. A separate remote mode refreshes from the official API;
both paths apply identical validation and transactional upsert behavior.

## D-018 — Non-root multi-stage containers

**Status:** Accepted

Backend and frontend images separate dependency/build work from runtime content
and run as unprivileged users. Compose is the local production-like contract:
PostgreSQL health precedes migrations/reference/seed work, which precedes API and
web health. Development defaults are not represented as production-ready secrets.

## D-019 — Layered CI with a real browser

**Status:** Accepted

Backend and frontend quality gates run independently, then an isolated PostgreSQL
job exercises the assembled system in Chromium. E2E identities and passwords are
synthetic, generated/masked at runtime, and never committed. Local screenshots are
opt-in so CI does not create repository diffs.

## D-020 — Tests must tolerate existing developer data

**Status:** Accepted

PostgreSQL integration tests refuse to run unless the database name ends in
`_test` and an explicit allow flag is set. Exact baseline primary keys constrain
cleanup. Unique content and a fresh database remain the final validation path.

## D-021 — Separate browser-cookie and API-bearer contracts

**Status:** Accepted

The browser authenticates with a same-origin HttpOnly JWT cookie and double-submit
CSRF token; JavaScript never receives the JWT. Production requires `Secure`.
Automation and API clients retain explicit bearer login. Both contracts use the
same database token-version revocation rule.

## D-022 — Serialize financial invariants by agreement

**Status:** Accepted

Every mutation that can change effective value or allocated transfers locks the
agreement row before evaluating PostgreSQL aggregates. This simple lock order is
preferred over retrying an unsafe check-then-write workflow.

## D-023 — Initialization must be explicit and content-idempotent

**Status:** Accepted

Reference import updates a row only when official content is distinct. Synthetic
seed is disabled by default and records a durable insert-once marker; later edits
or deletions are never recreated by startup.

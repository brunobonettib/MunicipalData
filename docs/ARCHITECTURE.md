# Architecture

## System context

MunicipalData is a modular monolith with a separately built single-page web
application. PostgreSQL is the only durable store. All business APIs are
versioned under `/api/v1`; `/health` and `/ready` are operational contracts.

```mermaid
flowchart TB
    User[Portfolio user] --> Web[React SPA]
    Web --> Nginx[Nginx static server and reverse proxy]
    Nginx --> API[FastAPI application]
    API --> PostgreSQL[(PostgreSQL 18)]
    Maintainer[Local maintainer] --> CLI[uv CLI commands]
    CLI --> PostgreSQL
    Snapshot[Bundled IBGE snapshot] --> CLI
    IBGE[Public IBGE API] -. explicit refresh .-> CLI
```

Docker Compose creates one private network. The default topology publishes only
the frontend on `127.0.0.1`; API and PostgreSQL remain internal. An explicit
loopback-only debug override exposes them for local development. Backend and
frontend run as non-root users and have independent health checks. Nginx serves immutable
assets, applies security headers, supports SPA fallback, and proxies API health
and domain paths.

## Backend boundaries

```text
backend/src/municipaldata/
├── api/             routers and FastAPI dependency providers
├── core/            configuration, exceptions, handlers, and rate limiting
├── database/        engine, session boundary, and SQLAlchemy models
├── data/            validated offline reference catalogue
├── etl/             extraction, normalization, classification, and reports
├── models/          framework-independent domain records
├── repositories/    persistence contracts and SQLAlchemy adapters
├── schemas/         external Pydantic contracts
├── scripts/         migration-adjacent maintenance and seed commands
├── services/        use cases, financial rules, imports, and security
└── main.py          application composition and process entry point
```

Requests flow inward through stable contracts:

```mermaid
flowchart LR
    Request --> Router
    Router --> Schema[Pydantic schema]
    Router --> Service[Application service]
    Service --> Repository
    Repository --> ORM[SQLAlchemy]
    ORM --> DB[(PostgreSQL)]
    Service --> Domain[Domain rules]
```

Each request receives a SQLAlchemy session. Successful requests commit and
exceptions roll back, making the request the transaction boundary. Semantic
audit events are written in that same session, so an audit failure rolls back the
domain mutation. Expected
application, validation, and framework errors share a safe `code`/`message`
envelope without echoing submitted secrets or raw row values.

## Relational model

```mermaid
erDiagram
    MUNICIPALITIES ||--o{ AGREEMENTS : receives
    AGENCIES ||--o{ AGREEMENTS : grants
    FILE_IMPORTS ||--o{ IMPORT_ROWS : stages
    FILE_IMPORTS ||--o{ IMPORT_ERRORS : records
    FILE_IMPORTS o|--o{ AGREEMENTS : promotes
    AGREEMENTS ||--o{ TRANSFERS : contains
    AGREEMENTS ||--o{ AMENDMENTS : changes
    ACCESS_ROLES ||--o{ USERS : authorizes
    USERS o|--o{ AUDIT_EVENTS : performs
```

UUIDs are internal identifiers. Explicit business keys prevent duplicate
municipalities, agencies, agreements, transfers, and amendments. Money is always
`NUMERIC(16,2)` in PostgreSQL and `Decimal` in Python. UTC-aware timestamps are
used for persistence and audit events.

## Import and promotion flow

1. The upload boundary reads at most the configured limit plus one byte.
2. Extension, MIME/content, workbook structure, row count, and canonical layout
   are checked in memory.
3. Values remain objects until explicitly normalized; monetary text goes directly
   to `Decimal`, never through binary floating point.
4. OpenPyXL loads formulas as inert text. Formula-like values are rejected and
   issue CSV cells are protected from spreadsheet injection.
5. Rows are classified as valid, invalid, or duplicate by normalized business key.
6. SHA-256 identifies source content. A repeated file reuses the immutable result.
7. Normalized rows, issues, counters, and metadata commit atomically; raw bytes are
   never retained.
8. An explicit promotion resolves official municipalities and idempotently creates
   financial records linked to the import. Reference rows and existing business
   keys are loaded in batches to avoid per-row query growth.

## Financial rules

Agencies grant agreements to municipalities. Agreements aggregate transfers and
amendments. Planned, agreed, committed, effective, scheduled, and paid amounts
remain separate. Effective value is the agreed base plus signed value amendments.
Only non-cancelled transfers consume allocation capacity, and their total cannot
exceed the effective agreement value. Ordinary APIs change lifecycle status
instead of hard-deleting financial history.

Every capacity-affecting mutation locks the agreement row before calculating
PostgreSQL aggregates. This serializes competing transfer/agreement/amendment
changes and prevents check-then-write over-allocation.

These are explicit demonstration assumptions, not official regulatory rules.

## Identity and authorization

Persistent roles are ADMIN, ANALYST, and VIEWER. Passwords use Argon2id. Expiring
HS256 access tokens contain identity, role hint, issued/expiry times, a unique ID,
and token version. Every protected request reloads the active user and role from
PostgreSQL; logout, password rotation, or deactivation increments the version and
invalidates older tokens.

The browser receives the JWT only in an `HttpOnly`, `SameSite=Lax` cookie and
submits a double-submit CSRF token on mutations. `Secure` is required in
production configuration. Explicit bearer login remains available for API tools.

FastAPI dependencies are the authorization boundary. VIEWER is read-only,
ANALYST manages imports and financial data, and ADMIN additionally manages users
and views audit history. The frontend hides unavailable actions only as a usability
aid. Mutations and authentication outcomes create audit events; request middleware
adds request IDs and structured metadata without bodies or tokens.

## Frontend architecture

The React SPA uses a small authentication context for cookie-session identity and
TanStack Query for server state. Route modules load lazily. Shared components
provide dialogs, pagination, status, feedback, and loading/empty/error states.
Recharts consumes dashboard API data. There are no operational frontend fixtures.

Vite proxies local development traffic. The production build is static and
origin-relative, so the same bundle works behind Nginx without embedding a host.

## Reference data and reproducibility

The IBGE maintenance command supports `remote` and `bundled` sources. The bundled
JSON is a validated 295-row snapshot used for deterministic/offline startup. The
remote mode explicitly refreshes from the public Localidades API and applies the
same validation before an idempotent upsert. Ordinary application requests never
depend on the external service.

## Deployment topology and CI

Compose startup orders database health, migration/reference work, optional
insert-once demonstration seed, API health,
then frontend health. Configuration comes from environment variables; production
mode rejects short or repository-style development JWT secrets.

GitHub Actions has independent backend and frontend gates followed by an isolated
end-to-end job. Each PostgreSQL job starts empty. CI applies migrations, imports
the bundled catalogue, seeds synthetic data, creates masked ephemeral users,
starts the API/Vite processes, and runs Chromium journeys. Backend CI enforces an
88% global coverage floor, critical-module thresholds, and Alembic metadata drift.

## Deliberate limitations

The modular monolith avoids premature distributed-system costs. Process-local
rate limiting is sufficient only for a single API instance. Browser token storage
is now protected by HttpOnly cookies; the absence of hosted
observability/TLS/backups and shared throttling remains a documented deployment
gap rather than a hidden production claim.

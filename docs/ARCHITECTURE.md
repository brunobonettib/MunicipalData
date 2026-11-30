# Architecture

## Current state

MunicipalData is a modular monolith. In Phase 3, the FastAPI backend uses focused
modules inside the `src` layout:

```text
backend/
├── src/municipaldata/
│   ├── api/             # Routers and dependency providers
│   ├── core/            # Application exceptions and HTTP translation
│   ├── database/        # SQLAlchemy engine, models, and session boundary
│   ├── models/          # Framework-independent domain records
│   ├── repositories/    # Persistence contracts and SQLAlchemy adapters
│   ├── schemas/         # Pydantic HTTP contracts
│   ├── services/        # Municipality use cases and rules
│   └── main.py          # Application factory and process entry point
├── alembic/             # Versioned PostgreSQL schema migrations
├── tests/               # Unit, endpoint, and PostgreSQL integration tests
└── pyproject.toml       # Package, test, and quality configuration
```

`municipaldata.main` creates the application, composes the top-level router, and
registers exception handlers. Municipality requests then follow this direction:

```text
HTTP request -> router -> injected service -> repository -> SQLAlchemy -> PostgreSQL
                   |              |
             Pydantic schema   domain model
```

Each request receives a SQLAlchemy session. The dependency commits successful
requests and rolls back exceptions, which makes the request a transaction
boundary. Unit tests inject a test-only repository double; integration tests use
the real PostgreSQL adapter.

## Initial decisions

### Modular monolith

A single deployable backend minimizes operational complexity while allowing clear
module boundaries. Microservices are not justified by the current scope.

### `src` layout

Application code lives under `src/municipaldata`. This prevents tests from
accidentally importing the repository folder instead of the installed package,
which exposes packaging errors earlier.

### Explicit health contract

`GET /health` uses a Pydantic response model. FastAPI validates and documents the
outgoing contract, while the endpoint remains independent of future database
health until that infrastructure exists.

### Versioned municipality routes

Domain routes start at `/api/v1`; the operational `/health` route remains
unversioned. This permits future contract evolution without treating process
health as a domain resource.

### HTTP and domain separation

Pydantic schemas validate external input and serialize output. The frozen
`Municipality` dataclass carries domain state without depending on FastAPI or
Pydantic. Route functions contain HTTP concerns, while `MunicipalityService`
owns uniqueness, timestamps, and not-found behavior.

### Dependency injection without a container

FastAPI's `Depends` injects a municipality service from an explicit provider.
Tests override that provider with an isolated repository. No external dependency
injection framework is justified.

### PostgreSQL as the authoritative store

PostgreSQL is the only durable database. The application does not silently fall
back to memory or SQLite. UUID primary keys, unique IBGE codes, format checks,
non-negative populations, source provenance, and state constraints are enforced
by migrations as well as request validation.

### Official municipality reference import

`municipaldata-import-ibge` downloads the public IBGE Localidades endpoint for
state code 42, validates the expected 295 unique municipality codes, and performs
one PostgreSQL upsert transaction. It stores the immediate geographic region and
marks records with `data_source=ibge`. Population remains null because the source
does not provide it.

### Portuguese text search

PostgreSQL's `unaccent` extension supports case- and accent-insensitive name
search, so `Florianopolis` matches `Florianópolis`. The extension is introduced
through its own migration.

### Tabular data pipeline

Phase 4 introduces a framework-independent processing pipeline:

```text
CSV/XLSX -> safe extraction -> canonical layout -> type normalization
         -> row validation -> business-key deduplication -> processing result
```

All columns are initially read as objects so Pandas cannot silently convert IBGE
codes or financial values. Brazilian money is parsed directly into `Decimal`.
OpenPyXL loads formulas as inert text with `data_only=False`; formula-like values
are rejected and never executed. A processing result separates valid, invalid,
and duplicate rows and can generate a UTF-8 CSV issue report protected against
spreadsheet injection.

### Transactional import boundary

The upload API reads at most the configured byte limit plus one byte, accepts only
CSV/XLSX, hashes content with SHA-256, and never stores the raw source file. A
successful request stages normalized valid rows and all issues in the same
request transaction. Identical content returns the existing immutable result.
Malformed files are recorded as failed imports before the safe `422` response so
operations retain a diagnostic trail.

### Financial domain

Agencies own agreements, municipalities receive them, and agreements aggregate
transfers and amendments. Business keys prevent duplicate records. Values are
stored as `NUMERIC(16,2)` and represented by `Decimal`; planned, agreed,
committed, effective, scheduled, and paid values remain separate. Effective value
equals the agreed base plus value amendments. Only non-cancelled transfers count
toward allocation capacity, and their total cannot exceed effective value.

Accepted staging rows are promoted explicitly and idempotently. Promotion creates
synthetic import agencies when necessary, resolves municipalities against the
official catalogue, and links each new agreement to its source import.

### Identity and authorization

Users reference one persistent ADMIN, ANALYST, or VIEWER role. Passwords use
Argon2id through `pwdlib`. Short-lived HS256 JWTs contain the user ID, issued and
expiry instants, unique token ID, role hint, and token version. Every protected
request reloads the active user and role from PostgreSQL; logout, password change,
or deactivation increments the version and invalidates all older tokens.

FastAPI dependencies enforce roles in the backend. VIEWER is read-only, ANALYST
may manage financial and import records, and ADMIN also manages users and reads
audit history. Successful mutations and login outcomes create audit records.
Request middleware adds a request ID and emits JSON-structured metadata without
request bodies, credentials, or tokens.

### Frontend application

The React single-page application is a separate Vite build. An authentication
provider owns the in-browser access token lifecycle; TanStack Query owns remote
server state and invalidation. Routes are loaded lazily, the protected layout is
shared, and ADMIN-only pages are guarded in navigation while the backend remains
the authorization authority.

Tailwind utilities and a small application stylesheet implement the MunicipalData
design language. Radix Dialog supplies accessible modal behavior, Recharts renders
API-backed indicators, and reusable state components cover loading, empty, error,
feedback, status, and pagination behavior. Vite proxies local API traffic without
embedding backend URLs in components.

### Consistent expected errors

Application, validation, and framework HTTP errors use the same `code` and
`message` envelope. Validation responses may add field-level `details`, but omit
the submitted input to reduce accidental data exposure.

### IBGE identifier assumption

Phase 2 validates municipality codes structurally as seven digits beginning with
`42`, the Santa Catarina state prefix. It does not yet prove that a code exists in
the official IBGE catalogue; catalogue reconciliation belongs to a future data
or persistence phase.

### Dependency policy

Only dependencies needed by the active phase are installed. Pandas, spreadsheet
processing, authentication, and frontend dependencies remain out of scope through
Phase 3.

## Security boundary

The repository may contain only public, officially available, or synthetic data.
Secrets and private source files must remain outside Git. Current health output
contains no environment or infrastructure details.

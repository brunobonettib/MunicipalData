# Architecture

## Current state

MunicipalData is a modular monolith. In Phase 2, the FastAPI backend uses focused
modules inside the `src` layout:

```text
backend/
├── src/municipaldata/
│   ├── api/             # Routers and dependency providers
│   ├── core/            # Application exceptions and HTTP translation
│   ├── models/          # Framework-independent domain records
│   ├── repositories/    # Current in-memory data access
│   ├── schemas/         # Pydantic HTTP contracts
│   ├── services/        # Municipality use cases and rules
│   └── main.py          # Application factory and process entry point
├── tests/               # Endpoint tests with isolated dependencies
└── pyproject.toml       # Package, test, and quality configuration
```

`municipaldata.main` creates the application, composes the top-level router, and
registers exception handlers. Municipality requests then follow this direction:

```text
HTTP request -> router -> injected service -> in-memory repository
                   |              |
             Pydantic schema   domain model
```

The repository is a process-lifetime adapter, not durable persistence. It will be
replaced by PostgreSQL infrastructure only after Phase 3 is approved.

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

Only dependencies needed by the active phase are installed. PostgreSQL,
SQLAlchemy, Alembic, Pandas, authentication, and frontend dependencies remain out
of scope through Phase 2.

## Security boundary

The repository may contain only public, officially available, or synthetic data.
Secrets and private source files must remain outside Git. Current health output
contains no environment or infrastructure details.

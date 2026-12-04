# MunicipalData API

Python 3.13 FastAPI modular monolith backed exclusively by PostgreSQL.

## Install and prepare

Requirements: `uv` 0.13+ and PostgreSQL 18 (the root Compose file provides it).

```powershell
docker compose -f docker-compose.yml -f docker-compose.debug.yml up -d db
Set-Location backend
uv sync --dev
uv run alembic upgrade head
uv run municipaldata-import-ibge --source bundled
uv run municipaldata-seed-demo
```

The bundled source contains the validated 295 official Santa Catarina municipality
records and works offline. Use `--source remote` for an explicit refresh from the
public IBGE Localidades API. Both modes validate count, state prefix, and uniqueness
and then upsert in one transaction.

## Run

```powershell
uv run uvicorn municipaldata.main:app --reload
```

- API: <http://127.0.0.1:8000>
- OpenAPI: <http://127.0.0.1:8000/docs>
- Liveness: `GET /health`
- Database readiness: `GET /ready`

## Authentication

Create a local user through the non-echoed password prompt:

```powershell
uv run municipaldata-create-user `
  --email admin.local@municipaldata.invalid `
  --name "Local Administrator" `
  --role ADMIN
```

Use `--rotate-password` to replace an existing password and revoke older tokens.
API login is `POST /api/v1/auth/login`; send the returned bearer token to
protected endpoints. The SPA uses `/api/v1/auth/browser/login`, which sets an
HttpOnly session cookie and a CSRF cookie/header contract. ADMIN manages
`/api/v1/users` and `/api/v1/audit-events`.

## Main APIs

| Area | Base path |
| --- | --- |
| Municipalities | `/api/v1/municipalities` |
| Agencies | `/api/v1/agencies` |
| Agreements and history | `/api/v1/agreements` |
| Transfers | `/api/v1/transfers` |
| Amendments | `/api/v1/amendments` |
| Imports, preview, reports, promotion | `/api/v1/imports` |
| Dashboard and CSV summary | `/api/v1/financial` |
| Authentication and current user | `/api/v1/auth` |

Upload `../data/samples/agreements_demo.csv` or `.xlsx` as multipart field `file`.
Repeated content returns the existing SHA-256-addressed result. Raw uploaded files
are not retained.

## Maintenance commands

```powershell
uv run municipaldata-generate-samples
uv run municipaldata-export-ibge-snapshot
uv run municipaldata-import-ibge --source bundled
uv run municipaldata-seed-demo
```

Snapshot export is a maintainer command for a previously validated database; review
its diff before committing a new official reference version.

## Verify

```powershell
uv run ruff check .
uv run ruff format --check .
uv run coverage run -m pytest
uv run coverage report
uv run pytest -m integration
uv build
```

Integration tests require an explicitly allowed database whose name ends in
`_test`; they snapshot exact primary keys and clean only records created by the
test. The final checkpoint passed 92 tests without skips at 90% coverage.

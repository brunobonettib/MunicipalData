# MunicipalData API

Backend API built with Python 3.13 and FastAPI.

## Requirements

- Python 3.13 managed or discoverable by `uv`
- `uv` 0.13 or newer

The global `python` command is not required when Python is managed by `uv`.

## Install

From the `backend` directory:

```powershell
uv sync --dev
```

From the repository root, start PostgreSQL and then apply migrations:

```powershell
docker compose up -d db
Set-Location backend
uv run alembic upgrade head
uv run municipaldata-import-ibge
```

The import command fetches the 295 Santa Catarina municipalities from the public
IBGE Localidades API and performs an idempotent PostgreSQL upsert. Names and
immediate geographic regions are official public reference data; population is
left null because that endpoint does not provide it.

Generate the deterministic CSV/XLSX ETL samples when needed:

```powershell
uv run municipaldata-generate-samples
```

The generated files under `data/samples/` intentionally contain valid, invalid,
duplicate, locale-specific, and formula-like records. They contain synthetic
financial information only.

## Run locally

```powershell
uv run uvicorn municipaldata.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`. Useful endpoints:

- Health check: `GET http://127.0.0.1:8000/health`
- Dependency readiness: `GET http://127.0.0.1:8000/ready`
- OpenAPI UI: `http://127.0.0.1:8000/docs`
- OpenAPI document: `http://127.0.0.1:8000/openapi.json`

## Municipality API

Municipality routes use the `/api/v1/municipalities` base path:

| Method | Path | Result |
| --- | --- | --- |
| `POST` | `/api/v1/municipalities` | Create a municipality |
| `GET` | `/api/v1/municipalities?offset=0&limit=20` | List municipalities |
| `GET` | `/api/v1/municipalities/{ibge_code}` | Get by IBGE code |
| `PATCH` | `/api/v1/municipalities/{ibge_code}` | Partially update |
| `DELETE` | `/api/v1/municipalities/{ibge_code}` | Delete |

Example with synthetic data:

```powershell
$body = @{
    ibge_code = "4299999"
    name = "Synthetic Municipality"
    region = "Synthetic Region"
    population = 12345
} | ConvertTo-Json

Invoke-RestMethod `
    -Method Post `
    -Uri "http://127.0.0.1:8000/api/v1/municipalities" `
    -ContentType "application/json" `
    -Body $body
```

Municipality data is stored in PostgreSQL. Search is case- and accent-insensitive,
and list requests support region, sort field, and sort direction filters.

## File import API

Submit synthetic/public agreement data as multipart CSV or XLSX:

```powershell
Invoke-RestMethod `
    -Method Post `
    -Uri "http://127.0.0.1:8000/api/v1/imports" `
    -Form @{ file = Get-Item "../data/samples/agreements_demo.csv" }
```

History is available at `GET /api/v1/imports`; detail, normalized preview, and
downloadable issue report use `/{import_id}`, `/{import_id}/preview`, and
`/{import_id}/report`. Identical file content reuses the existing result. Raw
uploaded files are never retained.

Accepted rows can be promoted idempotently with
`POST /api/v1/imports/{import_id}/promote`.

## Financial API and demo data

Run the deterministic seed after the IBGE reference import:

```powershell
uv run municipaldata-seed-demo
```

The command can be repeated safely and creates clearly labelled synthetic data.
Financial routes are available under `/api/v1/agencies`, `/agreements`,
`/transfers`, and `/amendments`. Consolidated indicators use
`GET /api/v1/financial/dashboard`; a UTF-8 summary is available at
`GET /api/v1/financial/reports/summary.csv`.

## Local users and authentication

Create users after migrations without placing a password in shell history; the
command prompts securely:

```powershell
uv run municipaldata-create-user `
    --email admin.local@example.invalid `
    --name "Administrador Local" `
    --role ADMIN
```

Use `--rotate-password` to replace an existing local password and revoke earlier
tokens. Login uses `POST /api/v1/auth/login`; send the returned token as
`Authorization: Bearer <token>`. User and audit administration use
`/api/v1/users` and `/api/v1/audit-events` and require ADMIN.

The package also provides a non-reloading local command:

```powershell
uv run municipaldata
```

## Verify

```powershell
uv run pytest
uv run pytest -m integration
uv run ruff check .
uv run ruff format --check .
uv build
```

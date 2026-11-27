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

## Run locally

```powershell
uv run uvicorn municipaldata.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`. Useful endpoints:

- Health check: `GET http://127.0.0.1:8000/health`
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

The Phase 2 repository is in memory: municipality data is lost whenever the API
process stops. PostgreSQL persistence belongs to Phase 3.

The package also provides a non-reloading local command:

```powershell
uv run municipaldata
```

## Verify

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

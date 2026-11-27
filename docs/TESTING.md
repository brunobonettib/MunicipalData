# Testing strategy

## Test layers

- Unit tests cover validation, normalization, calculations, and business rules.
- API tests cover contracts, errors, authorization, filters, and pagination.
- PostgreSQL integration tests cover dialect-specific constraints, transactions,
  migrations, and repository behavior.
- Frontend tests cover critical components, forms, permissions, and error states.
- Playwright tests cover the principal full-stack user journeys.

SQLite may support isolated tests but is never considered sufficient evidence for
PostgreSQL-specific behavior.

## Current validated baseline

Validated on 2026-11-27 with Python 3.13.18:

- `uv run pytest`: 12 passed.
- `uv run ruff check .`: passed.
- `uv run ruff format --check .`: passed.
- `uv build`: source distribution and wheel built successfully.

## Backend commands

Run from `backend/`:

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv build
```

Commands and results will be expanded as database and frontend layers are added.

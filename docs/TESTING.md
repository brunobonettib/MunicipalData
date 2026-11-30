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

- `uv run pytest`: 55 passed, including PostgreSQL integration tests and CSV/XLSX
  parity, precision, validation, formula, upload idempotency, rollback, preview,
  failure-audit, financial integrity, filters, history, and reporting tests.
- Authentication coverage validates Argon2id, failed login audit, login/logout,
  token revocation, role boundaries, weak passwords, CORS, and rate limiting.
- `npm run lint`: passed with ESLint 10 and TypeScript rules.
- `npm test`: 4 Vitest tests passed for protected navigation, login/token storage,
  domain status translation, and Brazilian monetary presentation.
- `npm run build`: TypeScript and Vite production build passed with lazy route
  chunks.
- `npm audit --audit-level=high`: zero known vulnerabilities reported.
- `uv run ruff check .`: passed.
- `uv run ruff format --check .`: passed.
- `uv build`: source distribution and wheel built successfully.
- Alembic on isolated `municipaldata_test`: upgrade, downgrade, and re-upgrade
  passed.
- Official import executed twice: final table count remained 295.
- Demonstration seed executed twice: final counts remained 5 agencies,
  20 agreements, 40 transfers, and 5 amendments.
- Synthetic CSV and XLSX: both classified 13 total, 3 valid, 9 invalid, and 1
  duplicate record.

## Backend commands

Run from `backend/`:

```powershell
uv run pytest
uv run pytest -m integration
uv run ruff check .
uv run ruff format --check .
uv build
```

Commands and results will be expanded as database and frontend layers are added.

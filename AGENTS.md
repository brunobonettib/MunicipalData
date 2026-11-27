# MunicipalData agent guidelines

## Project scope

MunicipalData is a portfolio application for processing and querying public or
synthetic municipal financial data. It is not an official government system.

## Engineering rules

- Use Python 3.13 and idiomatic Python; do not introduce C# or .NET.
- Keep a modular monolith and add abstractions only when a concrete use case needs
  them.
- Keep HTTP contracts, business rules, persistence, and ETL responsibilities
  separate.
- Use English for technical names, type hints for application code, and UTC for
  audit timestamps.
- Represent money with `Decimal` in Python and `NUMERIC` in PostgreSQL; never use
  `float` for monetary calculations.
- Use only public, officially available, or synthetic data.
- Never commit `.env` files, credentials, tokens, local databases, private
  spreadsheets, or sensitive data.
- Add dependencies only when the current feature requires them.
- Continue autonomously through the approved roadmap phases after each phase is
  validated and documented.
- Create local, focused commits at validated phase checkpoints.
- Do not push, publish, expose services, create remote resources, use paid
  services, modify global computer settings, or perform destructive actions
  without explicit authorization.

## Required workflow

1. Inspect the repository and preserve unrelated user changes.
2. Implement the current roadmap phase, validate it, and continue to the next
   phase without requesting approval.
3. Run relevant tests and quality checks; never claim an unexecuted result.
4. Update `docs/ROADMAP.md`, `docs/ARCHITECTURE.md`, and
   `docs/CHANGELOG.md` when the implementation changes them.
5. Update `docs/EXECUTION_STATE.md` at every meaningful checkpoint.
6. Report decisions, limitations, commands, and actual verification results.

## Current commands

Run these commands from `backend/`:

```powershell
uv sync --dev
uv run uvicorn municipaldata.main:app --reload
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

# MunicipalData

MunicipalData is a portfolio project for centralizing, validating, and querying
public or synthetic municipal financial data. It is inspired by common public
administration data challenges, but it is not an official Government of Santa
Catarina system.

The project currently contains the Phase 2 backend foundation: a Python 3.13
FastAPI application with health and versioned municipality endpoints, Pydantic
contracts, consistent errors, dependency injection, automated tests, and local
quality tools.

## Repository structure

```text
MunicipalData/
├── backend/              # FastAPI application and automated tests
├── docs/                 # Roadmap, architecture, and change history
├── AGENTS.md             # Permanent development guidance
└── .gitignore            # Files that must not be versioned
```

See [`backend/README.md`](backend/README.md) for local setup and execution.

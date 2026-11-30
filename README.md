# MunicipalData

MunicipalData is a portfolio project for centralizing, validating, and querying
public or synthetic municipal financial data. It is inspired by common public
administration data challenges, but it is not an official Government of Santa
Catarina system.

The project currently contains the validated Phase 5 backend: a Python 3.13
FastAPI application backed by PostgreSQL, official municipality reference data,
safe CSV/XLSX normalization, transactional content-addressed imports, exact
financial management, consolidated indicators, deterministic demo data,
JWT authentication, backend RBAC, auditing, consistent contracts, and automated
unit and integration tests.

## Repository structure

```text
MunicipalData/
├── backend/              # FastAPI application and automated tests
├── frontend/             # React administration application and tests
├── docs/                 # Architecture, data, security, testing, and progress
├── docker-compose.yml    # Local PostgreSQL infrastructure
├── .env.example          # Documented local configuration contract
├── AGENTS.md             # Permanent development guidance
└── .gitignore            # Files that must not be versioned
```

See [`backend/README.md`](backend/README.md) and
[`frontend/README.md`](frontend/README.md) for local setup and execution.

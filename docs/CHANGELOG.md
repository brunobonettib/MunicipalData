# Changelog

All notable project changes are recorded here. Dates use ISO 8601.

## 2026-11-27

### Added

- Initial FastAPI application and `GET /health` endpoint.
- Automated health endpoint test with Pytest.
- Ruff and Pytest development configuration.
- Root and backend documentation.
- Permanent agent guidance, roadmap, and architecture records.
- Versioned municipality CRUD endpoints with pagination.
- Pydantic municipality, health, and standard error contracts.
- Municipality service and temporary thread-safe in-memory repository.
- FastAPI dependency provider with isolated test overrides.
- Application, validation, and framework HTTP exception handlers.
- Endpoint tests for municipality success, conflict, not-found, validation, and
  deletion behavior.

### Changed

- Replaced placeholder package metadata and removed a personal e-mail address.
- Expanded ignore rules for generated, local, and sensitive files.
- Moved the health endpoint into an `APIRouter` module.
- Introduced an application factory in the FastAPI entry point.

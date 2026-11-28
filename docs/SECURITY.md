# Security model

## Data classification

The repository accepts public reference data and explicitly synthetic business
data only. Credentials, tokens, private spreadsheets, production data, and local
`.env` files must not be committed.

## Current controls

- Pydantic input validation with unexpected fields rejected.
- Consistent errors that omit submitted input values.
- Business identifiers validated before service execution.
- No secrets embedded in application code.
- Database settings loaded from environment variables, with documented local-only
  defaults.
- Parameterized SQLAlchemy statements and database constraints.
- Generated and local-sensitive artifacts excluded by `.gitignore`.
- Upload byte and row limits, extension/content checks, and no raw-file retention.
- Formula-like cell rejection and CSV report formula-injection protection.
- SHA-256 content identity and parameterized durable import metadata.
- Argon2id password hashes; plaintext passwords are never persisted or logged.
- Expiring JWT access tokens with database-backed version revocation.
- Backend-enforced ADMIN, ANALYST, and VIEWER permissions.
- Restricted-origin CORS with an explicit method/header allowlist.
- Process-local login attempt limiting for the single-instance demonstration.
- Durable audit events and structured request logs without request bodies.

## Planned controls

- Shared rate-limit storage before any horizontal deployment.
- Central log collection and alerting in a future hosted environment.

Production configuration rejects the repository's local JWT secret. Horizontal
deployment would require a shared rate-limit store. The project makes no claim of
certified security or complete LGPD compliance.

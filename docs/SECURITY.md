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

## Planned controls

- Restrictive CORS and production secret requirements.
- Argon2id password hashing and expiring JWT access tokens.
- Backend-enforced ADMIN, ANALYST, and VIEWER permissions.
- Structured logs without credentials or sensitive payloads.
- Audit records for security-sensitive and financial changes.

This portfolio project does not claim certified security or complete LGPD
compliance.

# Security model

## Data classification

Only official public reference data and explicitly synthetic business data are
allowed. Credentials, bearer tokens, private spreadsheets, production exports,
local databases, and `.env` files must never be committed.

## Implemented controls

### Identity and access

- Argon2id password hashes; plaintext passwords are neither stored nor logged.
- Password strength validation and normalized unique e-mail addresses.
- Expiring JWTs with unique IDs and a database-backed token version.
- Immediate account-wide revocation on logout, password rotation, or deactivation.
- Backend-enforced ADMIN, ANALYST, and VIEWER roles on every protected endpoint.
- Bounded, thread-safe process-local login limiting by client IP and identity.
- Forwarded client addresses are honored only from configured trusted proxy networks.

### API and browser boundary

- Pydantic validation with unexpected fields rejected.
- Parameterized SQLAlchemy access and database constraints.
- Restricted-origin CORS and explicit methods/headers.
- Safe error envelopes that do not echo request input.
- Request IDs and structured logs without request bodies, tokens, or passwords.
- Nginx CSP, anti-framing, MIME sniffing protection, and referrer policy.
- Production mode rejects short and known development-style JWT secrets.
- Browser JWTs use `HttpOnly`, `SameSite=Lax` cookies; state changes require a
  matching CSRF cookie/header, and production requires the `Secure` flag.
- API clients may still use an explicit bearer-token contract.

### Files and data processing

- Upload byte/row limits and extension/content/layout checks.
- ZIP entry, expanded-size, compression-ratio, worksheet-dimension, and row bounds.
- CSV/XLSX parsing without macro or formula execution.
- Formula-like cell rejection and issue-report spreadsheet-injection protection.
- SHA-256 content identity and transactional normalized staging.
- No raw-file retention; safe row diagnostics only.
- Exact `Decimal`/`NUMERIC` money handling and domain constraints.

### Delivery and repository

- Non-root backend and frontend runtime users.
- Locked dependency graphs, digest-pinned images, SHA-pinned CI actions, and
  automated update review through Dependabot.
- Health/readiness probes and dependency-ordered startup.
- Git ignore rules for secrets, environments, databases, logs, test artifacts, and
  generated build outputs.
- CI permissions restricted to read repository contents.
- Synthetic CI passwords generated and masked at runtime.

## Verification

Automated coverage includes weak passwords, hash behavior, login failure, cookie
CSRF, token revocation, trusted proxy resolution, final-admin concurrency, role
boundaries, CORS, throttling, semantic audit rollback, VIEWER API `403`, unsafe
production secrets, file attacks, import limits, and transaction rollback.
The final `pip-audit` and npm high-severity audit found no known vulnerabilities.

## Threat and limitation notes

- Login throttling is in process memory. Multiple replicas require a shared,
  atomic store such as Redis and deployment-level abuse controls.
- HS256 is appropriate for this single trusted API boundary. Multi-service token
  verification may justify asymmetric signing and rotation infrastructure.
- IP addresses in audit records are operational metadata; a real controller must
  define retention, access, and privacy policy.
- No claim of penetration testing, certified security, or complete LGPD compliance
  is made.

## Production checklist (not executed)

Before an authorized internet deployment:

1. Supply strong secrets through a managed secret store and rotate local defaults.
2. Terminate TLS, set `MUNICIPALDATA_BROWSER_COOKIE_SECURE=true`, and narrow CORS.
3. Add shared throttling, WAF/edge limits, centralized logs, metrics, and alerts.
4. Run container/SBOM vulnerability scans and independent security testing.
5. Define encrypted backups, restoration drills, retention, incident response, and
   data-controller responsibilities.

No deployment or remote infrastructure was created during this project.

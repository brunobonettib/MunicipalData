# Final technical audit

Date: 2026-11-30

Scope: backend, PostgreSQL model, ETL, security, frontend, containers, CI, tests,
and repository hygiene. The review used source inspection, real PostgreSQL tests,
Chromium journeys, HTTP checks, dependency audits, and container health evidence.

## Summary

| Severity | Open | Corrected in review |
| --- | ---: | ---: |
| Critical | 0 | 0 |
| High | 0 | 0 |
| Medium | 2 documented | 3 |
| Low | 2 documented | 2 |

No critical or high issue remains within the approved local portfolio scope.

## Corrected findings

### Medium — per-row queries during import promotion

The promotion path previously queried municipality, agency, and agreement for
each accepted row. Near the 10,000-row limit this produced avoidable N+1 behavior.
It now loads municipalities, agencies, and existing agreement keys in batches,
creates missing synthetic agencies together, and retains one transactional flush.

### Medium — integration tests assumed an empty database

Content hashes could collide with legitimate sample imports in a populated
developer database. Tests now use test-specific content and scoped/before-after
counts, preserving unrelated data.

### Medium — incomplete browser-level security journey

Playwright already covered analyst and viewer flows but did not prove user
administration, audit visibility, logout, and server-side token revocation as one
real journey. An ADMIN scenario now creates a synthetic user, reads its HTTP audit
event, logs out, and verifies the previous bearer token returns `401`.

### Low — mixed test-runner discovery

Vitest initially discovered the Playwright file. Its include pattern is now
restricted to `src/**/*.test.ts(x)`.

### Low — production secret validation was too narrow

Production settings rejected only one repository default. Validation now rejects
short, `local-*`, `development-*`, and change-before-production secrets.

## Open medium limitations

### Browser token storage

Access tokens are stored in `localStorage`. The strict CSP and absence of unsafe
third-party scripts reduce risk, but an internet-facing deployment should move to
`HttpOnly`, `Secure`, `SameSite` cookies or a backend-for-frontend. This requires a
deliberate authentication-contract change and CSRF design, so it is documented
rather than introduced into the local portfolio scope.

### Single-process rate limiter

Login throttling is process-local. It is correct for the one-instance Compose
demonstration but not for horizontal replicas. A shared atomic store and edge
controls are required before scaling.

## Open low limitations

- CI configuration is syntax-validated and locally reproduced, but the hosted
  GitHub Actions run cannot occur without an authorized push.
- The chart library produces a relatively large lazy chunk. Route splitting keeps
  it out of unrelated routes; further reduction is optional portfolio tuning.

## Area conclusions

- **Backend:** clear HTTP/schema/service/persistence boundaries, typed application
  code, consistent errors, bounded pagination, explicit request transactions.
- **Database:** UUID keys, business uniqueness, checks, indexes, FKs, Alembic
  lifecycle, exact `NUMERIC(16,2)`, rollback and idempotency coverage.
- **ETL:** bounded safe parsing, inert formulas, direct `Decimal` conversion,
  deterministic deduplication, safe diagnostics, content identity, no raw retention.
- **Security:** Argon2id, expiring/versioned JWTs, backend RBAC, audit/request IDs,
  restricted CORS, upload controls, CSP, non-root images, clean dependency audits.
- **Frontend:** real API state, accessible dialogs/labels, protected routes,
  responsive layouts, error/loading/empty states, Brazilian money/date formatting.
- **Infrastructure:** reproducible locked builds, health ordering, persistent volume,
  offline reference data, isolated CI database, masked synthetic E2E identities.

# Post-remediation technical audit

Date: 2026-12-03

Scope: source, Git history, PostgreSQL schema/data, ETL, security, frontend,
containers, CI, tests, documentation, and publication hygiene. This supersedes
the optimistic 2026-11-30 audit; historical claims remain in Git history.

## Disposition

| Severity | Independent findings | Corrected | Accepted open |
| --- | ---: | ---: | ---: |
| Critical | 0 | 0 | 0 |
| High | 4 | 4 | 0 |
| Medium | 15 | 15 | 0 |
| Low | 4 | 4 | 0 |

The detailed, evidence-linked before/after table is maintained in
`REMEDIATION_TRACKER.md`.

## Quality conclusion by area

- **Architecture:** the modular monolith has useful HTTP/schema/service/
  persistence/ETL boundaries without a distributed-system tax. Semantic auditing
  now shares the mutation transaction.
- **Financial integrity:** Python uses `Decimal`, PostgreSQL uses `NUMERIC(16,2)`,
  and allocation invariants are serialized by agreement-row locks. Real races
  reject one writer rather than over-allocate.
- **Relational model:** business keys, foreign keys, indexes and exact amendment
  checks are migration-backed. Alembic metadata has no drift.
- **ETL:** uploads are bounded before parsing, malformed CSV/XLSX inputs become
  safe diagnostics, formulas remain inert, raw bytes are not retained, and
  upload/promotion replay is concurrency-safe.
- **Security:** Argon2id, active-user reload, versioned JWT revocation, backend
  RBAC, HttpOnly cookie/CSRF browser flow, bounded throttling, trusted-proxy IPs,
  transactional audit, and non-root containers are all exercised.
- **Frontend:** exact cents survive presentation/aggregation; supported edits are
  reachable; mobile drawer focus and table keyboard access are tested. Axe found
  and drove correction of real contrast/scroll-region defects.
- **Delivery:** default DB/API exposure was removed, secrets are required outside
  Git, supply-chain references are pinned, seed is opt-in, and reference import is
  content-idempotent.
- **Tests:** the final clean run is 92/92 backend, 4/4 frontend unit, and 8/8 E2E;
  global coverage is 90% with explicit critical-module gates. Passing counts are
  supported by adversarial transaction, malformed-file, CSRF, RBAC and race tests.

## Confirmed limitations, not defects hidden as readiness

- Process-local throttling is valid only for the single API replica.
- No local test proves a deployed TLS/WAF/backup/restore/observability program.
- Automated accessibility has not established full manual WCAG conformance.
- Hosted CI has not run because no push was authorized.
- A repository license still requires the owner's explicit choice.

## Publication opinion

MunicipalData is a strong senior-level portfolio project for local review: it
demonstrates data engineering, transactional PostgreSQL reasoning, explicit money
semantics, browser/API security, accessible full-stack workflows, reproducible
delivery, and honest evidence. It is technically ready for a public repository
after the owner selects a license and performs the final secret/privacy checklist.
It is not represented as an internet-production government system; deployment
controls remain a separate engineering phase.

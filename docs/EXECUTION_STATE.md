# Autonomous execution state

Last updated: 2026-12-04

## Current phase

Phase 10 hardening remains complete. Phase 11 professional GitHub publication is
complete at `https://github.com/brunobonettib/MunicipalData`. The public `main`
branch preserves the development history, and hosted CI run `47366883096` passed
all backend, frontend, and Chromium jobs. Gitleaks 8.30.1 scanned the complete
17-commit pre-publication history with no leaks after review of one synthetic fixture.

MIT licensing, data notices, a bilingual README, and six real browser screenshots
are present. Validation used a fresh `municipaldata_phase11_test` database and
separate loopback ports. That stack is stopped with its volume retained. The
principal stack remains healthy at `127.0.0.1:8080/ready` and was not tested against.

## Verified delivery state

- Backend: Python 3.13.18, **92 passed** on a new PostgreSQL 18 `_test` database;
  no skips in the final run.
- Coverage: **90% global** with an 88% floor; every critical-module threshold
  passed (`client_ip.py` reached 100%).
- Ruff lint and format, Alembic drift check, wheel, and source distribution passed.
- Frontend: Prettier, ESLint, **4 Vitest tests**, TypeScript, and Vite production
  build passed.
- End to end: **8 Chromium journeys** passed, including cookie/CSRF auth, RBAC,
  logout revocation, import replay, mobile focus behavior, and axe WCAG A/AA
  serious-violation checks.
- Dependency audits: `pip-audit` and `npm audit --audit-level=high` found no known
  vulnerabilities.
- Containers: pinned images built; migrations reached `20261201_0007`; backend
  runs as `municipaldata`; all services are healthy.
- Network: the principal stack publishes only `127.0.0.1:8080`; DB and API have
  no host binding. The explicit debug override uses loopback-only bindings.
- Upload boundary: 2 KiB returned 201, 5.5 MB returned the application JSON 413,
  and 7 MB returned the Nginx JSON 413.
- Seed: opt-in marker stayed single and repeated execution preserved 20 agreements
  and 40 transfers.
- Concurrency: financial capacity, import/promotion, and final-admin races were
  exercised with real concurrent PostgreSQL sessions.

## Principal database preservation

The schema was advanced from migration `0005` to `0007` after a zero-row legacy
amendment audit. All financial, import, role, user, and audit table counts and
fingerprints were identical immediately before and after the migration. The final
state remains 295 municipalities, 5 agencies, 20 agreements, 40 transfers, 5
amendments, 0 imports, 3 roles, 3 users, and 1 audit event.

Final restart exposed an old idempotency defect that rewrote reference
`updated_at` metadata. The 295 unchanged catalogue timestamps were normalized,
the upsert was fixed, and a second restart preserved the complete catalogue hash.
No functional reference value or principal financial/security row changed.

## Remaining deployment gates

- Add TLS, managed secrets, shared throttling, backups, observability, WAF, and
  disaster-recovery controls before any internet deployment.
- Treat all financial data/rules as synthetic demonstration material, not an
  official accounting specification.

## External actions not performed

Source publication, repository security configuration, and the `v1.0.0` source
release were performed. No application deployment, DNS change, paid service,
remote database, or public exposure of a local service occurred.

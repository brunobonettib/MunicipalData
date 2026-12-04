# MunicipalData roadmap

Status legend: `[x]` complete, `[ ]` pending.

## Phase 1 — Foundation

- [x] Establish the Python package, quality tools, health endpoint, and baseline documentation.

## Phase 2 — Backend fundamentals

- [x] Separate routers, schemas, services, errors, and injected dependencies.
- [x] Implement the first versioned municipality contracts and tests.

## Phase 3 — PostgreSQL persistence

- [x] Add SQLAlchemy, Alembic, PostgreSQL constraints, search, and readiness.
- [x] Import and validate all 295 official Santa Catarina municipalities.

## Phase 4 — Data engineering

- [x] Safely extract and normalize CSV/XLSX data without formula execution.
- [x] Classify valid, invalid, and duplicate rows and generate safe reports.

## Phase 5 — Transactional ETL

- [x] Add controlled uploads, SHA-256 idempotency, staging, history, preview,
  failure audit, issue reports, and explicit promotion.

## Phase 6 — Financial domain

- [x] Implement agencies, agreements, transfers, amendments, history, exact
  financial rules, consolidated indicators, reports, and deterministic demo data.

## Phase 7 — Security and audit

- [x] Add Argon2id authentication, expiring/revocable JWTs, ADMIN/ANALYST/VIEWER
  RBAC, audit trails, structured logs, CORS, and login throttling.

## Phase 8 — Frontend

- [x] Deliver the responsive React administration application and all operational
  workflows backed by the real API.

## Phase 9 — Professional delivery

- [x] Bundle the validated official IBGE snapshot for offline startup.
- [x] Containerize the non-root API and frontend with integrated health checks.
- [x] Add GitHub Actions for backend, frontend, PostgreSQL, audit, and Chromium E2E.
- [x] Add Playwright tests covering analyst, viewer, admin, audit, logout,
  responsive, import, and financial full-stack flows.
- [x] Generate and inspect desktop/mobile screenshots from the live stack.
- [x] Complete architecture, data, security, usage, test, and delivery docs.
- [x] Perform final review and correct isolation and production-secret gaps.
- [x] Prepare for publication without pushing or creating remote resources.
- [x] Add interview, chronological .NET-to-Python study, and technical audit guides.

## Future evolution (outside the approved phases)

- [ ] Add a shared rate-limit store before horizontal scaling.
- [ ] Add hosted observability, backups, TLS, and secret management when authorized.
- [ ] Add richer versioned reference datasets when a concrete analysis requires them.

## Phase 10 — Hardening, audit remediation, and publication preparation

- [x] Isolate integration and E2E databases and prove preservation of demonstration data.
- [x] Correct high-severity financial concurrency, exposure, and resource-limit findings.
- [x] Correct or explicitly justify every medium and low independent-audit finding.
- [x] Investigate controlled XLSX, network-binding, and accessibility hypotheses.
- [x] Re-run backend, frontend, PostgreSQL, Playwright, security, migration, and container validation.
- [x] Reconcile architecture, security, testing, educational, audit, and execution documentation.
- [x] Complete an adversarial post-remediation review and publication-readiness decision.

## Phase 11 — Professional GitHub publication

- [x] Re-audit the complete local history for credentials and sensitive artifacts.
- [x] Add MIT licensing, third-party/data notices, bilingual presentation, and six validated screenshots.
- [x] Re-run backend, frontend, PostgreSQL concurrency, E2E, build, migration, and dependency checks.
- [ ] Create and configure the public GitHub repository and push `main`.
- [ ] Confirm the hosted CI workflow is green on the published commit.
- [ ] Publish the annotated `v1.0.0` tag and GitHub release.

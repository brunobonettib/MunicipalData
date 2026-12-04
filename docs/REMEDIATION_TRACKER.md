# Phase 10 remediation tracker

Finalized on 2026-12-03. The independent inventory contained **4 high, 15
medium, and 4 low findings**. No critical finding was identified. All actionable
findings in the authorized local scope were corrected; residual deployment
limitations are explicitly accepted below.

## Demonstration database preservation

Before remediation, the principal database contained 295 municipalities, 5
agencies, 20 agreements, 40 transfers, 5 amendments, 0 imports, 3 roles, 3 users,
and 1 audit event. Migrations `0006` and `0007` were applied after confirming zero
legacy amendment violations. Hashes and counts for all financial, security,
import, role, user, and audit tables were identical before and after migration.

The old reference importer was discovered during final restart to rewrite all 295
municipality `updated_at` values even when content was unchanged. Names and
regions matched both the committed IBGE snapshot and the live official response
295/295. Those metadata timestamps were normalized once to their original
creation timestamp, the upsert was made conditional, and a subsequent restart
preserved the complete municipality fingerprint (`295|b20fee...`). No principal
financial, user, audit, or import row was created, removed, or changed.

## Findings before and after

| ID | Severity | Before / evidence | Correction | Final evidence | Status |
| --- | --- | --- | --- | --- | --- |
| H01 | High | Transfer capacity was checked without locking. | Agreement row `FOR UPDATE` plus aggregate validation. | Real two-session 175000 + 2×75000 race: one commit, one controlled conflict, total 250000 ≤ 275000. | corrected |
| H02 | High | Agreement/amendment changes could reduce value below allocations. | One capacity invariant covers agreement, amendment, and transfer mutations. | PostgreSQL regression tests reject retroactive reductions with 409. | corrected |
| H03 | High | Compose exposed DB/API broadly and had predictable secret fallbacks. | External required secrets; internal DB/API; loopback web; explicit debug override. | Live inspection: DB/API ports `null`; web only `127.0.0.1:8080`; all healthy. | corrected |
| H04 | High | Login limiter had attacker-controlled unbounded keys and trusted forwarding too broadly. | Bounded, locked TTL/LRU dimensions plus trusted-proxy IP resolution. | Cardinality/IP rotation tests; `client_ip.py` 100% coverage. | corrected |
| M01 | Medium | Import/promotion check-then-insert races could yield 500. | Advisory transaction lock by hash and conflict-safe inserts/requery. | Concurrent upload and promotion tests on PostgreSQL. | corrected |
| M02 | Medium | Extreme numeric input could raise uncaught decimal errors. | Shared `NUMERIC(16,2)` parser and safe row diagnostics. | NaN, Infinity, exponent, excessive scale/digits tests. | corrected |
| M03 | Medium | ETL text limits diverged from persistence. | Central domain limits used by schemas/readers/processor. | Boundary and malformed-row regression tests. | corrected |
| M04 | Medium | Browser money used binary `Number`. | String/BigInt-cent formatting and summation; chart conversion isolated. | Exact `99999999999999.99` frontend test. | corrected |
| M05 | Medium | Browser bearer token persisted in `localStorage`. | Same-origin HttpOnly session cookie, CSRF double-submit, explicit bearer API retained. | Login/reload/CSRF/logout/revocation integration and E2E tests. | corrected |
| M06 | Medium | Post-commit generic auditing was imprecise and non-atomic. | Semantic audit events use the mutation transaction and real resource ID. | Injected audit failure rolls back the domain mutation. | corrected |
| M07 | Medium | Proxy upload limit conflicted with the 5 MiB application limit. | Nginx 6 MiB multipart allowance and JSON 413 handling. | 2 KiB→201; 5.5 MB→application 413; 7 MB→proxy 413. | corrected |
| M08 | Medium | Default startup seed rewrote/deleted edits. | Seed opt-in, insert-once marker, no update/recreation. | Repeated seed kept 20 agreements/40 transfers unchanged. | corrected |
| M09 | Medium | Concurrent updates could remove the final ADMIN. | Deterministic row locks and last-admin invariant. | Sequential and concurrent PostgreSQL tests. | corrected |
| M10 | Medium | Integration cleanup could touch developer data. | `_test` suffix + explicit flag guard; exact PK snapshot cleanup. | Main-DB attempt fails before cleanup; clean dedicated run 92/92. | corrected |
| M11 | Medium | ORM/Alembic constraint names drifted. | Names aligned and `alembic check` added to CI. | `No new upgrade operations detected.` | corrected |
| M12 | Medium | Amendment kinds accepted irrelevant fields. | Exact Pydantic and database VALUE/TERM/BOTH matrix. | Nine schema cases plus migration constraint; zero incompatible legacy rows. | corrected |
| M13 | Medium | Supported edits/status/password flows were missing in the UI. | Agency, agreement, transfer and user edit flows with confirmations/RBAC. | Playwright management journeys pass. | corrected |
| M14 | Medium | Hidden mobile navigation remained focusable. | Radix dialog drawer, trap, Escape, focus return; focusable tables and contrast fixes. | Keyboard journey and axe WCAG A/AA serious-violation check pass. | corrected |
| M15 | Medium | Documentation overstated readiness. | Roadmap, architecture, security, testing, audit and execution records reconciled. | Cross-document stale-claim scan and this evidence table. | corrected |
| L01 | Low | Image/action references were mutable. | Docker digests and GitHub Action commit SHAs pinned; Dependabot added. | Clean pinned image builds and rendered Compose. | corrected |
| L02 | Low | Test count obscured weak critical coverage. | Global 88% floor and per-critical-module gates. | 92 tests, 90% global, all critical thresholds pass. | corrected |
| L03 | Low | Frontend formatting/reviewability was inconsistent. | Prettier enforced locally and in CI; flows decomposed where changed. | Format, ESLint, Vitest and production build pass. | corrected |
| L04 | Low | License/provenance decisions were incomplete. | Publication checklist records hashes, origin and owner license decision. | Artifact SHA-256 values documented; license remains an explicit owner gate. | corrected |

## Investigated hypotheses

| Hypothesis | Result | Classification |
| --- | --- | --- |
| XLSX decompression/resource amplification | ZIP entry count, uncompressed aggregate, compression ratio, workbook dimensions and row limits are bounded; malformed workbooks return safe row/file errors. | Controlled risk, tests passed; not proven exploitable. |
| Effective network exposure | The former broad binding was confirmed, corrected, and live-inspected after recreation. | Confirmed finding H03, corrected. |
| Broader accessibility gaps | Axe found real contrast and scroll-region failures; both were corrected and the same test then passed. | Confirmed finding M14, corrected; no claim of full WCAG certification. |
| Reference import idempotency | Final restart exposed unconditional timestamp updates. Conditional `IS DISTINCT FROM` upsert and PostgreSQL regression were added. | Newly confirmed low operational defect, corrected. |

## Accepted residual limitations

- Login throttling remains process-local; horizontal deployment requires a shared
  atomic store and edge abuse controls.
- TLS, managed secrets, backups, hosted observability, WAF and disaster recovery
  remain deployment responsibilities outside this local portfolio scope.
- The owner must choose/add a license before public GitHub publication.
- Hosted GitHub Actions were not run because push/publication was prohibited;
  their commands were reproduced locally.

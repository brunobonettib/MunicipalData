# Public repository checklist

MunicipalData passed its local publication gate. Phase 11 authorizes the public
repository, push, security configuration, and `v1.0.0` source release, but not an
internet deployment of the application.

## License decision

- [x] MIT license added for original source and synthetic fixtures.
- [x] Dependency licenses and IBGE attribution boundaries documented in
  `THIRD_PARTY_NOTICES.md`.

## Data provenance

| Artifact | Classification | Origin / generation | SHA-256 |
| --- | --- | --- | --- |
| `backend/src/municipaldata/data/ibge_sc_municipalities.json` | Public reference data | IBGE Localidades API, state 42 endpoint; validated 295-record snapshot committed 2026-11-30 | `ada617b168d911ebbc5f8db295bf7578443f2c819269dba50426facf191bd8c2` |
| `data/samples/agreements_demo.csv` | Synthetic | Deterministic `municipaldata-generate-samples` output | `a7c019c69469ce7918f9191d88f7e6bdfa33c2ad350c9e9fba5ee7d3a5405c09` |
| `data/samples/agreements_demo.xlsx` | Synthetic | Deterministic `municipaldata-generate-samples` output | `fe451555b097d11f04d504cdb6286aa12ccce3406d38b17240cc2b5833c6752b` |

Official source: `https://servicodados.ibge.gov.br/api/v1/localidades/estados/42/municipios`.
The bundled JSON contains names, IBGE codes, and immediate regions only. No raw
financial file, credential, token, private spreadsheet, or personal production
data is stored in the repository.

## Pre-publication verification

- [x] Review Git history and `git status` for secrets and unintended artifacts.
- [x] Run the backend, frontend, E2E, dependency-audit, migration, and container
  commands recorded in `docs/TESTING.md`.
- [x] Confirm principal financial/security/import counts and checksums remain
  unchanged apart from migrations; normalize and fix the discovered reference
  timestamp-only upsert defect as documented in `REMEDIATION_TRACKER.md`.
- [x] Full-history Gitleaks 8.30.1 scan passed after review of one synthetic fixture.
- [x] Validation used external ephemeral credentials and an isolated `_test` database.
- [x] Dependabot alerts/security updates, secret scanning, and push protection enabled.
- [x] Hosted CI run `47366883096` passed all jobs on public `main`.
- [x] Annotated `v1.0.0` tag and initial public release published after CI passed.
- [ ] Re-check pinned image digests and GitHub Action SHAs through Dependabot.

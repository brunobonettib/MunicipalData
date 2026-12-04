# Public repository checklist

MunicipalData is technically prepared for a public source review, but publication
itself remains an owner-controlled action. No remote repository, push, release, or
deployment is part of Phase 10.

## Required owner decision

- [ ] Choose and add a `LICENSE` file before publication. MIT is recommended for
  this portfolio project because it is short, widely understood, and compatible
  with reuse, but only the copyright owner can make that legal choice. The absence
  of a license means the default copyright restrictions remain in force.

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
- [ ] Replace all local passwords and JWT secrets outside the repository.
- [ ] Enable branch protection and secret scanning after a remote is authorized.
- [ ] Re-check pinned image digests and GitHub Action SHAs through Dependabot.

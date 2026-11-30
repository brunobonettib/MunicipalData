# Data dictionary

The dictionary grows with versioned migrations. Names below are logical names;
physical PostgreSQL definitions are created by Alembic migrations.

## Municipality

| Field | Meaning | Current rule |
| --- | --- | --- |
| `id` | Internal identifier | UUID |
| `ibge_code` | Official external municipality code | Unique, seven digits, SC prefix `42` |
| `name` | Municipality name | Required, normalized text |
| `region` | Demonstration regional grouping | Required text |
| `state` | Federative unit | `SC` in current scope |
| `population` | Reference population | Optional, non-negative integer |
| `data_source` | Record provenance | `ibge` or `manual` |
| `created_at` | Creation instant | UTC |
| `updated_at` | Last update instant | UTC |

Physical table: `municipalities`.

- Primary key: `pk_municipalities` on UUID `id`.
- Business key: `uq_municipalities_ibge_code`.
- Checks: SC code format, `state = 'SC'`, non-negative population, allowed source.
- Search indexes: municipality name and region.
- Official source: `https://servicodados.ibge.gov.br/api/v1/localidades/estados/42/municipios`.

The runtime bundle `municipaldata/data/ibge_sc_municipalities.json` contains the
validated 295-row official catalogue used for offline and CI reproducibility. It
stores IBGE code, official name, immediate region, state, and source provenance;
it contains no financial or personal data. The remote refresh applies the same
catalogue validation before persistence.

## Agreement import layout

| Canonical field | Accepted examples | Rule |
| --- | --- | --- |
| `external_id` | Identificador Externo | Optional text |
| `municipality_ibge_code` | Código IBGE, Cód. IBGE | Seven-digit SC code |
| `municipality_name` | Município, Nome do Município | Required normalized text |
| `agency` | Órgão | Required normalized text |
| `agreement_number` | Número Convênio, Nº Convênio | Required business key part |
| `description` | Objeto, Descrição | Required; formula-like content rejected |
| `total_amount` | Valor Total | Non-negative `Decimal`, two decimal places |
| `start_date` | Data Início | Supported date format |
| `end_date` | Data Fim | Not earlier than start date |
| `status` | Situação | Planned, active, completed, cancelled, suspended |

Duplicate key: agreement number + municipality IBGE code + agency, normalized
case-insensitively. The first valid occurrence is retained for preview; later
occurrences are classified as duplicates.

## File import

`file_imports` stores source name, SHA-256 hash, byte size, processing status,
record counters, and UTC timestamps. The hash is unique and makes repeated
uploads idempotent. `import_rows` stores only normalized valid JSON payloads and
their source row. `import_errors` stores safe row, field, code, and description
diagnostics. Raw source files are not retained.

## Financial domain

| Entity | Business key | Important financial fields |
| --- | --- | --- |
| `agencies` | `code`; unique `name` | Active and synthetic provenance flags |
| `agreements` | Agency + municipality + agreement number | Planned, agreed, committed amounts |
| `transfers` | Agreement + transfer number | Amount, date, scheduled/paid/cancelled status |
| `amendments` | Agreement + amendment number | Value delta and/or amended end date |

All monetary columns use PostgreSQL `NUMERIC(16,2)`. Effective agreement value is
the agreed amount plus value-amendment deltas. Paid totals include only `PAID`
transfers; scheduled and cancelled values are never presented as paid. Synthetic
records carry `synthetic=true` and descriptions identify their demonstration
nature.

## Security and audit

`access_roles` contains the fixed ADMIN, ANALYST, and VIEWER profiles. `users`
stores normalized lowercase e-mail, display name, Argon2id hash, active state,
token version, role, and login/timestamp metadata. Plaintext passwords and tokens
are never stored.

`audit_events` records actor (nullable for failed login), action, resource,
request ID, IP address, safe JSON details, and UTC creation time. Audit details
must not contain passwords, bearer tokens, raw uploaded rows, or request bodies.

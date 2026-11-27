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

# Data dictionary

The dictionary grows with versioned migrations. Names below are logical names;
physical PostgreSQL definitions are added when their migrations are implemented.

## Municipality

| Field | Meaning | Current rule |
| --- | --- | --- |
| `id` | Internal identifier | UUID |
| `ibge_code` | Official external municipality code | Unique, seven digits, SC prefix `42` |
| `name` | Municipality name | Required, normalized text |
| `region` | Demonstration regional grouping | Required text |
| `state` | Federative unit | `SC` in current scope |
| `population` | Reference population | Optional, non-negative integer |
| `created_at` | Creation instant | UTC |
| `updated_at` | Last update instant | UTC |

The current Phase 2 storage is in memory. PostgreSQL column types, constraints,
and index names will be documented during Phase 3.

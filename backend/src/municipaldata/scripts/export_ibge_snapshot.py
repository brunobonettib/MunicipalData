"""Export the validated PostgreSQL IBGE catalogue as a deterministic snapshot."""

import json
from pathlib import Path

from sqlalchemy import select

from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.database.session import SessionLocal
from municipaldata.scripts.import_ibge_municipalities import (
    BUNDLED_CATALOGUE,
    EXPECTED_SC_MUNICIPALITY_COUNT,
)


def main() -> None:
    with SessionLocal() as session:
        records = session.scalars(
            select(MunicipalityRecord)
            .where(MunicipalityRecord.data_source == "ibge")
            .order_by(MunicipalityRecord.name, MunicipalityRecord.ibge_code)
        ).all()
    if len(records) != EXPECTED_SC_MUNICIPALITY_COUNT:
        raise RuntimeError(
            f"Expected {EXPECTED_SC_MUNICIPALITY_COUNT} official records; "
            f"found {len(records)}."
        )
    payload = [
        {"ibge_code": row.ibge_code, "name": row.name, "region": row.region}
        for row in records
    ]
    target = Path(BUNDLED_CATALOGUE)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Exported {len(payload)} official municipalities to {target}.")

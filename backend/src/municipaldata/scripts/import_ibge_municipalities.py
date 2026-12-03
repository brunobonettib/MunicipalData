"""Import Santa Catarina municipalities from the public IBGE Localidades API."""

import argparse
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from uuid import uuid4

from sqlalchemy import or_
from sqlalchemy.dialects.postgresql import insert

from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.database.session import SessionLocal

IBGE_MUNICIPALITIES_URL = (
    "https://servicodados.ibge.gov.br/api/v1/localidades/estados/42/municipios"
    "?orderBy=nome"
)
EXPECTED_SC_MUNICIPALITY_COUNT = 295
BUNDLED_CATALOGUE = Path(__file__).parents[1] / "data" / "ibge_sc_municipalities.json"


@dataclass(frozen=True, slots=True)
class IbgeMunicipality:
    """Validated subset of one IBGE Localidades API record."""

    ibge_code: str
    name: str
    region: str


def fetch_ibge_payload() -> object:
    """Download the current official municipality catalogue."""
    request = Request(
        IBGE_MUNICIPALITIES_URL,
        headers={"User-Agent": "MunicipalData/0.1 (+portfolio project)"},
    )
    with urlopen(request, timeout=30) as response:  # noqa: S310
        return json.load(response)


def parse_ibge_payload(payload: object) -> list[IbgeMunicipality]:
    """Validate and normalize the external response before persistence."""
    if not isinstance(payload, list):
        raise ValueError("IBGE response must be a list.")

    municipalities: list[IbgeMunicipality] = []
    for item in payload:
        if not isinstance(item, dict):
            raise ValueError("IBGE municipality record must be an object.")
        immediate_region = item.get("regiao-imediata")
        if not isinstance(immediate_region, dict):
            raise ValueError("IBGE municipality is missing its immediate region.")

        ibge_code = str(item.get("id", ""))
        name = item.get("nome")
        region = immediate_region.get("nome")
        if (
            len(ibge_code) != 7
            or not ibge_code.startswith("42")
            or not isinstance(name, str)
            or not name.strip()
            or not isinstance(region, str)
            or not region.strip()
        ):
            raise ValueError("IBGE municipality contains invalid required fields.")
        municipalities.append(
            IbgeMunicipality(
                ibge_code=ibge_code,
                name=" ".join(name.split()),
                region=" ".join(region.split()),
            )
        )

    return validate_catalogue(municipalities)


def parse_bundled_payload(payload: object) -> list[IbgeMunicipality]:
    """Validate the repository snapshot generated from the official response."""
    if not isinstance(payload, list):
        raise ValueError("Bundled IBGE catalogue must be a list.")
    municipalities = []
    for item in payload:
        if not isinstance(item, dict):
            raise ValueError("Bundled municipality record must be an object.")
        ibge_code = item.get("ibge_code")
        name = item.get("name")
        region = item.get("region")
        if (
            not isinstance(ibge_code, str)
            or len(ibge_code) != 7
            or not ibge_code.startswith("42")
            or not isinstance(name, str)
            or not name.strip()
            or not isinstance(region, str)
            or not region.strip()
        ):
            raise ValueError("Bundled municipality contains invalid fields.")
        municipalities.append(IbgeMunicipality(ibge_code, name, region))
    return validate_catalogue(municipalities)


def validate_catalogue(
    municipalities: list[IbgeMunicipality],
) -> list[IbgeMunicipality]:
    """Enforce the expected complete and unique Santa Catarina catalogue."""
    if len(municipalities) != EXPECTED_SC_MUNICIPALITY_COUNT:
        raise ValueError(
            "Unexpected Santa Catarina municipality count: "
            f"{len(municipalities)}. Expected {EXPECTED_SC_MUNICIPALITY_COUNT}."
        )
    if len({item.ibge_code for item in municipalities}) != len(municipalities):
        raise ValueError("IBGE response contains duplicate municipality codes.")
    return municipalities


def import_municipalities(municipalities: list[IbgeMunicipality]) -> int:
    """Upsert official reference data in one transaction."""
    now = datetime.now(UTC)
    values: list[dict[str, Any]] = [
        {
            "id": uuid4(),
            "ibge_code": item.ibge_code,
            "name": item.name,
            "region": item.region,
            "state": "SC",
            "population": None,
            "data_source": "ibge",
            "created_at": now,
            "updated_at": now,
        }
        for item in municipalities
    ]
    statement = insert(MunicipalityRecord).values(values)
    statement = statement.on_conflict_do_update(
        index_elements=[MunicipalityRecord.ibge_code],
        set_={
            "name": statement.excluded.name,
            "region": statement.excluded.region,
            "data_source": statement.excluded.data_source,
            "updated_at": now,
        },
        where=or_(
            MunicipalityRecord.name.is_distinct_from(statement.excluded.name),
            MunicipalityRecord.region.is_distinct_from(statement.excluded.region),
            MunicipalityRecord.data_source.is_distinct_from(
                statement.excluded.data_source
            ),
        ),
    )
    with SessionLocal.begin() as session:
        session.execute(statement)
    return len(municipalities)


def main() -> None:
    """Fetch, validate, and persist the official municipality catalogue."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        choices=("remote", "bundled"),
        default="remote",
        help="Use the live IBGE API or the versioned official snapshot.",
    )
    args = parser.parse_args()
    if args.source == "remote":
        municipalities = parse_ibge_payload(fetch_ibge_payload())
    else:
        with BUNDLED_CATALOGUE.open(encoding="utf-8") as source:
            municipalities = parse_bundled_payload(json.load(source))
    processed = import_municipalities(municipalities)
    print(f"Processed {processed} official IBGE municipalities from {args.source}.")

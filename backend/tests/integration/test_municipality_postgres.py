"""PostgreSQL-backed municipality integration tests."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.main import app
from municipaldata.repositories.municipality import SqlAlchemyMunicipalityRepository
from municipaldata.services.municipality import MunicipalityService

pytestmark = pytest.mark.integration


def test_sql_repository_persists_filters_and_updates(
    postgres_session: Session,
) -> None:
    service = MunicipalityService(SqlAlchemyMunicipalityRepository(postgres_session))
    created = service.create(
        ibge_code="4299999",
        name="Synthetic Integration Municipality",
        region="Synthetic Integration Region",
        population=100,
    )
    postgres_session.commit()

    items, total = service.list(
        offset=0,
        limit=10,
        search="Integration",
        region="Synthetic Integration Region",
        sort_by="population",
        sort_order="desc",
    )
    updated = service.update("4299999", changes={"population": 200})
    postgres_session.commit()

    assert total == 1
    assert items[0].id == created.id
    assert updated.population == 200
    assert service.get_by_ibge_code("4299999").population == 200


def test_postgresql_constraints_reject_invalid_ibge_code(
    postgres_session: Session,
) -> None:
    now = datetime.now(UTC)
    postgres_session.add(
        MunicipalityRecord(
            id=uuid4(),
            ibge_code="1299999",
            name="Invalid State Municipality",
            region="Synthetic Region",
            state="SC",
            population=10,
            data_source="manual",
            created_at=now,
            updated_at=now,
        )
    )

    with pytest.raises(IntegrityError):
        postgres_session.flush()
    postgres_session.rollback()


def test_api_data_survives_new_http_client(postgres_session: Session) -> None:
    payload = {
        "ibge_code": "4299998",
        "name": "Persistent Synthetic Municipality",
        "region": "Synthetic Integration Region",
        "population": 321,
    }

    with TestClient(app) as first_client:
        create_response = first_client.post("/api/v1/municipalities", json=payload)
    with TestClient(app) as second_client:
        get_response = second_client.get("/api/v1/municipalities/4299998")
        ready_response = second_client.get("/ready")

    assert create_response.status_code == status.HTTP_201_CREATED
    assert get_response.status_code == status.HTTP_200_OK
    assert get_response.json()["name"] == payload["name"]
    assert ready_response.status_code == status.HTTP_200_OK
    assert postgres_session.scalar(
        select(MunicipalityRecord).where(MunicipalityRecord.ibge_code == "4299998")
    )

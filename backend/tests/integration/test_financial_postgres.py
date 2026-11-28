"""PostgreSQL-backed financial-domain API tests."""

from decimal import Decimal

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from municipaldata.database.models.financial import AgreementRecord
from municipaldata.main import app

pytestmark = pytest.mark.integration


def _create_agency(client: TestClient) -> dict[str, object]:
    response = client.post(
        "/api/v1/agencies",
        json={
            "code": "TEST-AGENCY",
            "name": "Órgão Sintético de Integração",
            "acronym": "OSI",
        },
    )
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


def _create_agreement(client: TestClient, agency_id: str) -> dict[str, object]:
    response = client.post(
        "/api/v1/agreements",
        json={
            "municipality_ibge_code": "4205407",
            "agency_id": agency_id,
            "external_id": "TEST-EXT-001",
            "agreement_number": "TEST-CONV-001",
            "description": "[DADO SINTÉTICO] Convênio de integração",
            "status": "ACTIVE",
            "planned_amount": "1300.00",
            "agreed_amount": "1000.00",
            "committed_amount": "900.00",
            "start_date": "2026-01-01",
            "end_date": "2026-12-31",
        },
    )
    assert response.status_code == status.HTTP_201_CREATED
    return response.json()


def test_financial_crud_filters_history_and_dashboard(
    postgres_session: Session,
) -> None:
    with TestClient(app) as client:
        agency = _create_agency(client)
        agreement = _create_agreement(client, str(agency["id"]))
        amendment = client.post(
            "/api/v1/amendments",
            json={
                "agreement_id": agreement["id"],
                "amendment_number": "TEST-AD-001",
                "kind": "BOTH",
                "amount_delta": "200.00",
                "new_end_date": "2027-03-31",
                "signed_at": "2026-06-01",
                "description": "[DADO SINTÉTICO] Acréscimo e prorrogação",
            },
        )
        transfer = client.post(
            "/api/v1/transfers",
            json={
                "agreement_id": agreement["id"],
                "transfer_number": "TEST-REP-001",
                "amount": "750.25",
                "transfer_date": "2026-07-10",
                "status": "PAID",
                "note": "[DADO SINTÉTICO] Parcela paga",
            },
        )
        detail = client.get(f"/api/v1/agreements/{agreement['id']}")
        filtered = client.get(
            "/api/v1/agreements",
            params={
                "municipality_ibge_code": "4205407",
                "agreement_status": "ACTIVE",
                "search": "integração",
            },
        )
        history = client.get(f"/api/v1/agreements/{agreement['id']}/history")
        dashboard = client.get("/api/v1/financial/dashboard")
        report = client.get("/api/v1/financial/reports/summary.csv")

    assert amendment.status_code == status.HTTP_201_CREATED
    assert transfer.status_code == status.HTTP_201_CREATED
    assert detail.status_code == status.HTTP_200_OK
    assert Decimal(detail.json()["effective_amount"]) == Decimal("1200.00")
    assert Decimal(detail.json()["paid_amount"]) == Decimal("750.25")
    assert filtered.json()["total"] == 1
    assert len(history.json()["items"]) == 3
    assert dashboard.status_code == status.HTTP_200_OK
    assert Decimal(dashboard.json()["agreed_amount"]) >= Decimal("1000.00")
    assert Decimal(dashboard.json()["effective_amount"]) >= Decimal("1200.00")
    assert Decimal(dashboard.json()["committed_amount"]) >= Decimal("900.00")
    assert Decimal(dashboard.json()["paid_amount"]) >= Decimal("750.25")
    assert report.content.startswith(b"\xef\xbb\xbfindicator;value")
    persisted = postgres_session.scalar(
        select(AgreementRecord).where(
            AgreementRecord.agreement_number == "TEST-CONV-001"
        )
    )
    assert persisted is not None
    assert persisted.agreed_amount == Decimal("1000.00")


def test_transfer_allocation_cannot_exceed_effective_agreement_value(
    postgres_session: Session,
) -> None:
    with TestClient(app) as client:
        agency = _create_agency(client)
        agreement = _create_agreement(client, str(agency["id"]))
        first = client.post(
            "/api/v1/transfers",
            json={
                "agreement_id": agreement["id"],
                "transfer_number": "TEST-REP-001",
                "amount": "800.00",
                "transfer_date": "2026-07-10",
                "status": "PAID",
            },
        )
        exceeding = client.post(
            "/api/v1/transfers",
            json={
                "agreement_id": agreement["id"],
                "transfer_number": "TEST-REP-002",
                "amount": "250.01",
                "transfer_date": "2026-08-10",
                "status": "SCHEDULED",
            },
        )

    assert first.status_code == status.HTTP_201_CREATED
    assert exceeding.status_code == status.HTTP_409_CONFLICT
    assert exceeding.json()["code"] == "transfer_conflict"


def test_duplicate_financial_business_keys_are_rejected(
    postgres_session: Session,
) -> None:
    with TestClient(app) as client:
        agency = _create_agency(client)
        agreement = _create_agreement(client, str(agency["id"]))
        duplicate_agency = client.post(
            "/api/v1/agencies",
            json={"code": "TEST-AGENCY", "name": "Outro órgão"},
        )
        duplicate_agreement = client.post(
            "/api/v1/agreements",
            json={
                "municipality_ibge_code": "4205407",
                "agency_id": agency["id"],
                "agreement_number": "TEST-CONV-001",
                "description": "Duplicado sintético",
                "status": "ACTIVE",
                "agreed_amount": "500.00",
                "start_date": "2026-01-01",
                "end_date": "2026-12-31",
            },
        )

    assert agreement["agreement_number"] == "TEST-CONV-001"
    assert duplicate_agency.status_code == status.HTTP_409_CONFLICT
    assert duplicate_agreement.status_code == status.HTTP_409_CONFLICT

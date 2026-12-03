"""PostgreSQL-backed financial-domain API tests."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from municipaldata.api.dependencies import get_audit_service
from municipaldata.core.exceptions import ResourceConflictError
from municipaldata.database.models.financial import AgencyRecord, AgreementRecord
from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.database.models.security import AuditEventRecord
from municipaldata.database.session import SessionLocal
from municipaldata.main import app
from municipaldata.services.financial import FinancialService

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
    audit_event = postgres_session.scalar(
        select(AuditEventRecord).where(
            AuditEventRecord.action == "AGREEMENT_CREATED",
            AuditEventRecord.resource_id == str(agreement["id"]),
        )
    )
    assert audit_event is not None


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


def test_capacity_check_serializes_concurrent_transfers(
    postgres_session: Session,
) -> None:
    suffix = uuid4().hex[:10].upper()
    municipality = postgres_session.scalar(
        select(MunicipalityRecord).where(MunicipalityRecord.ibge_code == "4205407")
    )
    assert municipality is not None
    agency = AgencyRecord(code=f"CC-{suffix}", name=f"Concurrent agency {suffix}")
    agreement = AgreementRecord(
        agency=agency,
        municipality_id=municipality.id,
        agreement_number=f"CC-{suffix}",
        description="Synthetic concurrency invariant",
        status="ACTIVE",
        planned_amount=Decimal("275000.00"),
        agreed_amount=Decimal("275000.00"),
        committed_amount=Decimal("275000.00"),
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
    )
    postgres_session.add_all([agency, agreement])
    postgres_session.flush()
    FinancialService(postgres_session).create_transfer(
        agreement_id=agreement.id,
        transfer_number=f"BASE-{suffix}",
        amount=Decimal("175000.00"),
        transfer_date=date(2026, 2, 1),
        status="PAID",
    )
    postgres_session.commit()

    barrier = Barrier(2)

    def create_concurrently(number: str) -> str:
        with SessionLocal() as session:
            barrier.wait(timeout=5)
            try:
                FinancialService(session).create_transfer(
                    agreement_id=agreement.id,
                    transfer_number=number,
                    amount=Decimal("75000.00"),
                    transfer_date=date(2026, 3, 1),
                    status="SCHEDULED",
                )
                session.commit()
                return "committed"
            except ResourceConflictError:
                session.rollback()
                return "rejected"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(
            executor.map(
                create_concurrently,
                (f"RACE-A-{suffix}", f"RACE-B-{suffix}"),
            )
        )

    postgres_session.expire_all()
    persisted = postgres_session.scalar(
        select(AgreementRecord).where(AgreementRecord.id == agreement.id)
    )
    assert persisted is not None
    assert sorted(results) == ["committed", "rejected"]
    assert FinancialService.paid_amount(persisted) <= Decimal("275000.00")
    active_total = sum(
        transfer.amount
        for transfer in persisted.transfers
        if transfer.status != "CANCELLED"
    )
    assert active_total == Decimal("250000.00")


def test_retroactive_changes_cannot_break_capacity(
    postgres_session: Session,
) -> None:
    with TestClient(app) as client:
        agency = _create_agency(client)
        agreement = _create_agreement(client, str(agency["id"]))
        transfer = client.post(
            "/api/v1/transfers",
            json={
                "agreement_id": agreement["id"],
                "transfer_number": "TEST-RETRO-REP",
                "amount": "800.00",
                "transfer_date": "2026-07-10",
                "status": "PAID",
            },
        )
        reduced_agreement = client.patch(
            f"/api/v1/agreements/{agreement['id']}",
            json={"agreed_amount": "799.99"},
        )
        reducing_amendment = client.post(
            "/api/v1/amendments",
            json={
                "agreement_id": agreement["id"],
                "amendment_number": "TEST-RETRO-AD",
                "kind": "VALUE",
                "amount_delta": "-200.01",
                "signed_at": "2026-08-01",
                "description": "Synthetic capacity regression",
            },
        )

    assert transfer.status_code == status.HTTP_201_CREATED
    assert reduced_agreement.status_code == status.HTTP_409_CONFLICT
    assert reducing_amendment.status_code == status.HTTP_409_CONFLICT


def test_audit_failure_rolls_back_domain_mutation(
    postgres_session: Session,
) -> None:
    suffix = uuid4().hex[:10].upper()

    class FailingAuditService:
        def record(self, **_values: object) -> None:
            raise RuntimeError("synthetic audit failure")

    app.dependency_overrides[get_audit_service] = lambda: FailingAuditService()
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            response = client.post(
                "/api/v1/agencies",
                json={"code": f"AUD-{suffix}", "name": f"Audit rollback {suffix}"},
            )
    finally:
        app.dependency_overrides.pop(get_audit_service, None)

    postgres_session.expire_all()
    assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert (
        postgres_session.scalar(
            select(AgencyRecord).where(AgencyRecord.code == f"AUD-{suffix}")
        )
        is None
    )

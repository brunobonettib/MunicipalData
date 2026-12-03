"""Financial-domain CRUD, dashboard, history, and report routes."""

import csv
from datetime import date
from decimal import Decimal
from io import StringIO
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from municipaldata.api.dependencies import (
    MutationAuditorDependency,
    get_financial_service,
    require_roles,
)
from municipaldata.database.models.financial import (
    AgreementRecord,
    AmendmentRecord,
    TransferRecord,
)
from municipaldata.schemas.error import ErrorResponse
from municipaldata.schemas.financial import (
    AgencyCreate,
    AgencyListResponse,
    AgencyResponse,
    AgencyUpdate,
    AgreementCreate,
    AgreementHistoryResponse,
    AgreementListResponse,
    AgreementResponse,
    AgreementUpdate,
    AmendmentCreate,
    AmendmentListResponse,
    AmendmentResponse,
    FinancialDashboardResponse,
    HistoryEvent,
    TransferCreate,
    TransferListResponse,
    TransferResponse,
    TransferUpdate,
)
from municipaldata.services.financial import FinancialService

router = APIRouter(
    tags=["Financial domain"],
    dependencies=[Depends(require_roles("ADMIN", "ANALYST", "VIEWER"))],
)
FinancialServiceDependency = Annotated[FinancialService, Depends(get_financial_service)]
ERRORS = {
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
    status.HTTP_409_CONFLICT: {"model": ErrorResponse},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
}


def agreement_response(
    record: AgreementRecord, service: FinancialService
) -> AgreementResponse:
    return AgreementResponse(
        id=record.id,
        municipality_id=record.municipality_id,
        municipality_ibge_code=record.municipality.ibge_code,
        municipality_name=record.municipality.name,
        agency_id=record.agency_id,
        agency_code=record.agency.code,
        agency_name=record.agency.name,
        import_id=record.import_id,
        external_id=record.external_id,
        agreement_number=record.agreement_number,
        description=record.description,
        status=record.status,
        planned_amount=record.planned_amount,
        agreed_amount=record.agreed_amount,
        committed_amount=record.committed_amount,
        effective_amount=service.effective_amount(record),
        paid_amount=service.paid_amount(record),
        start_date=record.start_date,
        end_date=record.end_date,
        synthetic=record.synthetic,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def transfer_response(record: TransferRecord) -> TransferResponse:
    return TransferResponse(
        id=record.id,
        agreement_id=record.agreement_id,
        agreement_number=record.agreement.agreement_number,
        municipality_name=record.agreement.municipality.name,
        transfer_number=record.transfer_number,
        amount=record.amount,
        transfer_date=record.transfer_date,
        status=record.status,
        note=record.note,
        synthetic=record.synthetic,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def amendment_response(record: AmendmentRecord) -> AmendmentResponse:
    return AmendmentResponse(
        id=record.id,
        agreement_id=record.agreement_id,
        agreement_number=record.agreement.agreement_number,
        amendment_number=record.amendment_number,
        kind=record.kind,
        amount_delta=record.amount_delta,
        new_end_date=record.new_end_date,
        signed_at=record.signed_at,
        description=record.description,
        synthetic=record.synthetic,
        created_at=record.created_at,
    )


@router.post(
    "/agencies",
    response_model=AgencyResponse,
    status_code=status.HTTP_201_CREATED,
    responses=ERRORS,
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def create_agency(
    payload: AgencyCreate,
    service: FinancialServiceDependency,
    auditor: MutationAuditorDependency,
) -> AgencyResponse:
    record = service.create_agency(**payload.model_dump())
    auditor.record("AGENCY_CREATED", "agency", str(record.id))
    return AgencyResponse.model_validate(record)


@router.get("/agencies", response_model=AgencyListResponse)
def list_agencies(
    service: FinancialServiceDependency,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    active: bool | None = None,
) -> AgencyListResponse:
    records, total = service.list_agencies(
        offset=offset, limit=limit, search=search, active=active
    )
    return AgencyListResponse(
        items=[AgencyResponse.model_validate(record) for record in records],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/agencies/{agency_id}", response_model=AgencyResponse, responses=ERRORS)
def get_agency(agency_id: UUID, service: FinancialServiceDependency) -> AgencyResponse:
    return AgencyResponse.model_validate(service.get_agency(agency_id))


@router.patch(
    "/agencies/{agency_id}",
    response_model=AgencyResponse,
    responses=ERRORS,
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def update_agency(
    agency_id: UUID,
    payload: AgencyUpdate,
    service: FinancialServiceDependency,
    auditor: MutationAuditorDependency,
) -> AgencyResponse:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    record = service.update_agency(agency_id, changes)
    auditor.record(
        "AGENCY_UPDATED",
        "agency",
        str(record.id),
        details={"changed_fields": sorted(changes)},
    )
    return AgencyResponse.model_validate(record)


@router.post(
    "/agreements",
    response_model=AgreementResponse,
    status_code=status.HTTP_201_CREATED,
    responses=ERRORS,
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def create_agreement(
    payload: AgreementCreate,
    service: FinancialServiceDependency,
    auditor: MutationAuditorDependency,
) -> AgreementResponse:
    record = service.create_agreement(**payload.model_dump())
    auditor.record("AGREEMENT_CREATED", "agreement", str(record.id))
    return agreement_response(record, service)


@router.get("/agreements", response_model=AgreementListResponse)
def list_agreements(
    service: FinancialServiceDependency,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    municipality_ibge_code: Annotated[str | None, Query(pattern=r"^42\d{5}$")] = None,
    region: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    agency_id: UUID | None = None,
    agreement_status: Literal[
        "PLANNED", "ACTIVE", "COMPLETED", "CANCELLED", "SUSPENDED"
    ]
    | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
    search: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
) -> AgreementListResponse:
    records, total = service.list_agreements(
        offset=offset,
        limit=limit,
        municipality_ibge_code=municipality_ibge_code,
        region=region,
        agency_id=agency_id,
        status=agreement_status,
        period_start=period_start,
        period_end=period_end,
        search=search,
    )
    return AgreementListResponse(
        items=[agreement_response(record, service) for record in records],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/agreements/{agreement_id}",
    response_model=AgreementResponse,
    responses=ERRORS,
)
def get_agreement(
    agreement_id: UUID, service: FinancialServiceDependency
) -> AgreementResponse:
    return agreement_response(service.get_agreement(agreement_id), service)


@router.patch(
    "/agreements/{agreement_id}",
    response_model=AgreementResponse,
    responses=ERRORS,
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def update_agreement(
    agreement_id: UUID,
    payload: AgreementUpdate,
    service: FinancialServiceDependency,
    auditor: MutationAuditorDependency,
) -> AgreementResponse:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    record = service.update_agreement(agreement_id, changes)
    auditor.record(
        "AGREEMENT_UPDATED",
        "agreement",
        str(record.id),
        details={"changed_fields": sorted(changes)},
    )
    return agreement_response(record, service)


@router.get(
    "/agreements/{agreement_id}/history",
    response_model=AgreementHistoryResponse,
    responses=ERRORS,
)
def agreement_history(
    agreement_id: UUID, service: FinancialServiceDependency
) -> AgreementHistoryResponse:
    agreement = service.get_agreement(agreement_id)
    events = [
        HistoryEvent(
            event_type="AGREEMENT",
            event_date=agreement.start_date,
            title=f"Convênio {agreement.agreement_number} iniciado",
            amount=agreement.agreed_amount,
            status=agreement.status,
        )
    ]
    events.extend(
        HistoryEvent(
            event_type="TRANSFER",
            event_date=item.transfer_date,
            title=f"Repasse {item.transfer_number}",
            amount=item.amount,
            status=item.status,
        )
        for item in agreement.transfers
    )
    events.extend(
        HistoryEvent(
            event_type="AMENDMENT",
            event_date=item.signed_at,
            title=f"Aditivo {item.amendment_number}",
            amount=item.amount_delta,
            status=item.kind,
        )
        for item in agreement.amendments
    )
    events.sort(key=lambda item: (item.event_date, item.title), reverse=True)
    return AgreementHistoryResponse(agreement_id=agreement.id, items=events)


@router.post(
    "/transfers",
    response_model=TransferResponse,
    status_code=status.HTTP_201_CREATED,
    responses=ERRORS,
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def create_transfer(
    payload: TransferCreate,
    service: FinancialServiceDependency,
    auditor: MutationAuditorDependency,
) -> TransferResponse:
    record = service.create_transfer(**payload.model_dump())
    auditor.record("TRANSFER_CREATED", "transfer", str(record.id))
    return transfer_response(record)


@router.get("/transfers", response_model=TransferListResponse)
def list_transfers(
    service: FinancialServiceDependency,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    agreement_id: UUID | None = None,
    municipality_ibge_code: Annotated[str | None, Query(pattern=r"^42\d{5}$")] = None,
    transfer_status: Literal["SCHEDULED", "PAID", "CANCELLED"] | None = None,
    period_start: date | None = None,
    period_end: date | None = None,
) -> TransferListResponse:
    records, total = service.list_transfers(
        offset=offset,
        limit=limit,
        agreement_id=agreement_id,
        municipality_ibge_code=municipality_ibge_code,
        status=transfer_status,
        period_start=period_start,
        period_end=period_end,
    )
    return TransferListResponse(
        items=[transfer_response(record) for record in records],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.patch(
    "/transfers/{transfer_id}",
    response_model=TransferResponse,
    responses=ERRORS,
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def update_transfer(
    transfer_id: UUID,
    payload: TransferUpdate,
    service: FinancialServiceDependency,
    auditor: MutationAuditorDependency,
) -> TransferResponse:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    record = service.update_transfer(transfer_id, changes)
    auditor.record(
        "TRANSFER_UPDATED",
        "transfer",
        str(record.id),
        details={"changed_fields": sorted(changes)},
    )
    return transfer_response(record)


@router.post(
    "/amendments",
    response_model=AmendmentResponse,
    status_code=status.HTTP_201_CREATED,
    responses=ERRORS,
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def create_amendment(
    payload: AmendmentCreate,
    service: FinancialServiceDependency,
    auditor: MutationAuditorDependency,
) -> AmendmentResponse:
    record = service.create_amendment(**payload.model_dump())
    auditor.record("AMENDMENT_CREATED", "amendment", str(record.id))
    return amendment_response(record)


@router.get("/amendments", response_model=AmendmentListResponse)
def list_amendments(
    service: FinancialServiceDependency,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    agreement_id: UUID | None = None,
) -> AmendmentListResponse:
    records, total = service.list_amendments(
        offset=offset, limit=limit, agreement_id=agreement_id
    )
    return AmendmentListResponse(
        items=[amendment_response(record) for record in records],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/financial/dashboard", response_model=FinancialDashboardResponse)
def financial_dashboard(
    service: FinancialServiceDependency,
) -> FinancialDashboardResponse:
    return FinancialDashboardResponse.model_validate(service.dashboard())


@router.get(
    "/financial/reports/summary.csv",
    responses={status.HTTP_200_OK: {"content": {"text/csv": {}}}},
)
def financial_summary_report(service: FinancialServiceDependency) -> Response:
    dashboard = FinancialDashboardResponse.model_validate(service.dashboard())
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";")
    writer.writerow(("indicator", "value"))
    for field in (
        "municipality_count",
        "agreement_count",
        "active_agreement_count",
        "agreed_amount",
        "effective_amount",
        "committed_amount",
        "paid_amount",
        "scheduled_amount",
    ):
        value: int | Decimal = getattr(dashboard, field)
        writer.writerow((field, str(value)))
    return Response(
        content=output.getvalue().encode("utf-8-sig"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="financial-summary.csv"'},
    )

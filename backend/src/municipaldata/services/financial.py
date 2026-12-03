"""Financial-domain use cases and consolidated queries."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from municipaldata.core.exceptions import (
    ResourceConflictError,
    ResourceNotFoundError,
)
from municipaldata.database.models.file_import import FileImportRecord
from municipaldata.database.models.financial import (
    AgencyRecord,
    AgreementRecord,
    AmendmentRecord,
    TransferRecord,
    utc_now,
)
from municipaldata.database.models.municipality import MunicipalityRecord

ZERO = Decimal("0.00")


class FinancialService:
    """Manage financial records while preserving money and business invariants."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create_agency(self, **values: Any) -> AgencyRecord:
        duplicate = self._session.scalar(
            select(AgencyRecord).where(
                or_(
                    AgencyRecord.code == values["code"],
                    func.lower(AgencyRecord.name) == values["name"].casefold(),
                )
            )
        )
        if duplicate is not None:
            raise ResourceConflictError(
                "agency", "An agency with the same code or name already exists."
            )
        record = AgencyRecord(**values, synthetic=True)
        self._session.add(record)
        self._session.flush()
        return record

    def get_agency(self, agency_id: UUID) -> AgencyRecord:
        record = self._session.get(AgencyRecord, agency_id)
        if record is None:
            raise ResourceNotFoundError("agency", str(agency_id))
        return record

    def list_agencies(
        self, *, offset: int, limit: int, search: str | None, active: bool | None
    ) -> tuple[list[AgencyRecord], int]:
        filters = []
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    AgencyRecord.name.ilike(pattern),
                    AgencyRecord.code.ilike(pattern),
                    AgencyRecord.acronym.ilike(pattern),
                )
            )
        if active is not None:
            filters.append(AgencyRecord.active.is_(active))
        total = (
            self._session.scalar(
                select(func.count()).select_from(AgencyRecord).where(*filters)
            )
            or 0
        )
        records = self._session.scalars(
            select(AgencyRecord)
            .where(*filters)
            .order_by(AgencyRecord.name, AgencyRecord.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(records), total

    def update_agency(self, agency_id: UUID, changes: dict[str, Any]) -> AgencyRecord:
        record = self.get_agency(agency_id)
        if changes.get("name") is not None:
            duplicate = self._session.scalar(
                select(AgencyRecord).where(
                    func.lower(AgencyRecord.name) == changes["name"].casefold(),
                    AgencyRecord.id != agency_id,
                )
            )
            if duplicate is not None:
                raise ResourceConflictError("agency", "Agency name already exists.")
        for field, value in changes.items():
            setattr(record, field, value)
        record.updated_at = utc_now()
        self._session.flush()
        return record

    def create_agreement(self, **values: Any) -> AgreementRecord:
        ibge_code = values.pop("municipality_ibge_code")
        municipality = self._session.scalar(
            select(MunicipalityRecord).where(MunicipalityRecord.ibge_code == ibge_code)
        )
        if municipality is None:
            raise ResourceNotFoundError("municipality", ibge_code)
        agency = self.get_agency(values["agency_id"])
        if not agency.active:
            raise ResourceConflictError("agreement", "The agency is inactive.")
        self._assert_agreement_key_available(
            agency.id, municipality.id, values["agreement_number"]
        )
        record = AgreementRecord(
            **values,
            municipality_id=municipality.id,
            synthetic=True,
        )
        self._session.add(record)
        self._session.flush()
        return self.get_agreement(record.id)

    def get_agreement(self, agreement_id: UUID) -> AgreementRecord:
        record = self._session.scalar(
            select(AgreementRecord)
            .where(AgreementRecord.id == agreement_id)
            .options(
                selectinload(AgreementRecord.agency),
                selectinload(AgreementRecord.municipality),
                selectinload(AgreementRecord.transfers),
                selectinload(AgreementRecord.amendments),
            )
        )
        if record is None:
            raise ResourceNotFoundError("agreement", str(agreement_id))
        return record

    def list_agreements(
        self,
        *,
        offset: int,
        limit: int,
        municipality_ibge_code: str | None,
        region: str | None,
        agency_id: UUID | None,
        status: str | None,
        period_start: date | None,
        period_end: date | None,
        search: str | None,
    ) -> tuple[list[AgreementRecord], int]:
        statement = select(AgreementRecord).join(AgreementRecord.municipality)
        filters = []
        if municipality_ibge_code:
            filters.append(MunicipalityRecord.ibge_code == municipality_ibge_code)
        if region:
            filters.append(MunicipalityRecord.region == region)
        if agency_id:
            filters.append(AgreementRecord.agency_id == agency_id)
        if status:
            filters.append(AgreementRecord.status == status)
        if period_start:
            filters.append(AgreementRecord.end_date >= period_start)
        if period_end:
            filters.append(AgreementRecord.start_date <= period_end)
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    AgreementRecord.agreement_number.ilike(pattern),
                    AgreementRecord.description.ilike(pattern),
                )
            )
        statement = statement.where(*filters)
        total = (
            self._session.scalar(select(func.count()).select_from(statement.subquery()))
            or 0
        )
        records = self._session.scalars(
            statement.options(
                selectinload(AgreementRecord.agency),
                selectinload(AgreementRecord.municipality),
                selectinload(AgreementRecord.transfers),
                selectinload(AgreementRecord.amendments),
            )
            .order_by(AgreementRecord.start_date.desc(), AgreementRecord.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(records), total

    def update_agreement(
        self, agreement_id: UUID, changes: dict[str, Any]
    ) -> AgreementRecord:
        record = self._lock_agreement(agreement_id)
        start_date = changes.get("start_date", record.start_date)
        end_date = changes.get("end_date", record.end_date)
        if end_date < start_date:
            raise ResourceConflictError(
                "agreement", "end_date cannot be earlier than start_date."
            )
        self._assert_agreement_capacity(
            record,
            agreed_amount=changes.get("agreed_amount", record.agreed_amount),
        )
        for field, value in changes.items():
            setattr(record, field, value)
        record.updated_at = utc_now()
        self._session.flush()
        return self.get_agreement(record.id)

    def create_transfer(self, **values: Any) -> TransferRecord:
        agreement = self._lock_agreement(values["agreement_id"])
        duplicate = self._session.scalar(
            select(TransferRecord).where(
                TransferRecord.agreement_id == agreement.id,
                TransferRecord.transfer_number == values["transfer_number"],
            )
        )
        if duplicate is not None:
            raise ResourceConflictError("transfer", "Transfer number already exists.")
        self._assert_transfer_capacity(
            agreement,
            amount=values["amount"],
            status=values["status"],
        )
        record = TransferRecord(**values, synthetic=True)
        self._session.add(record)
        self._session.flush()
        return self.get_transfer(record.id)

    def get_transfer(self, transfer_id: UUID) -> TransferRecord:
        record = self._session.scalar(
            select(TransferRecord)
            .where(TransferRecord.id == transfer_id)
            .options(
                selectinload(TransferRecord.agreement).selectinload(
                    AgreementRecord.municipality
                )
            )
        )
        if record is None:
            raise ResourceNotFoundError("transfer", str(transfer_id))
        return record

    def list_transfers(
        self,
        *,
        offset: int,
        limit: int,
        agreement_id: UUID | None,
        municipality_ibge_code: str | None,
        status: str | None,
        period_start: date | None,
        period_end: date | None,
    ) -> tuple[list[TransferRecord], int]:
        statement = (
            select(TransferRecord)
            .join(TransferRecord.agreement)
            .join(AgreementRecord.municipality)
        )
        filters = []
        if agreement_id:
            filters.append(TransferRecord.agreement_id == agreement_id)
        if municipality_ibge_code:
            filters.append(MunicipalityRecord.ibge_code == municipality_ibge_code)
        if status:
            filters.append(TransferRecord.status == status)
        if period_start:
            filters.append(TransferRecord.transfer_date >= period_start)
        if period_end:
            filters.append(TransferRecord.transfer_date <= period_end)
        statement = statement.where(*filters)
        total = (
            self._session.scalar(select(func.count()).select_from(statement.subquery()))
            or 0
        )
        records = self._session.scalars(
            statement.options(
                selectinload(TransferRecord.agreement).selectinload(
                    AgreementRecord.municipality
                )
            )
            .order_by(TransferRecord.transfer_date.desc(), TransferRecord.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(records), total

    def update_transfer(
        self, transfer_id: UUID, changes: dict[str, Any]
    ) -> TransferRecord:
        agreement_id = self._session.scalar(
            select(TransferRecord.agreement_id).where(TransferRecord.id == transfer_id)
        )
        if agreement_id is None:
            raise ResourceNotFoundError("transfer", str(transfer_id))
        agreement = self._lock_agreement(agreement_id)
        record = self._session.scalar(
            select(TransferRecord)
            .where(TransferRecord.id == transfer_id)
            .execution_options(populate_existing=True)
        )
        if record is None:
            raise ResourceNotFoundError("transfer", str(transfer_id))
        self._assert_transfer_capacity(
            agreement,
            amount=changes.get("amount", record.amount),
            status=changes.get("status", record.status),
            exclude_id=record.id,
        )
        for field, value in changes.items():
            setattr(record, field, value)
        record.updated_at = utc_now()
        self._session.flush()
        return self.get_transfer(record.id)

    def create_amendment(self, **values: Any) -> AmendmentRecord:
        agreement = self._lock_agreement(values["agreement_id"])
        duplicate = self._session.scalar(
            select(AmendmentRecord).where(
                AmendmentRecord.agreement_id == agreement.id,
                AmendmentRecord.amendment_number == values["amendment_number"],
            )
        )
        if duplicate is not None:
            raise ResourceConflictError("amendment", "Amendment number already exists.")
        delta = values.get("amount_delta") or ZERO
        new_effective_amount = self._effective_amount(agreement) + delta
        if new_effective_amount < ZERO:
            raise ResourceConflictError(
                "amendment", "The amendment would make the agreement value negative."
            )
        self._assert_agreement_capacity(
            agreement,
            effective_amount=new_effective_amount,
            resource="amendment",
        )
        new_end = values.get("new_end_date")
        if new_end is not None and new_end < agreement.start_date:
            raise ResourceConflictError(
                "amendment", "The amended end date precedes the agreement start date."
            )
        record = AmendmentRecord(**values, synthetic=True)
        self._session.add(record)
        self._session.flush()
        return self.get_amendment(record.id)

    def get_amendment(self, amendment_id: UUID) -> AmendmentRecord:
        record = self._session.scalar(
            select(AmendmentRecord)
            .where(AmendmentRecord.id == amendment_id)
            .options(selectinload(AmendmentRecord.agreement))
        )
        if record is None:
            raise ResourceNotFoundError("amendment", str(amendment_id))
        return record

    def list_amendments(
        self, *, offset: int, limit: int, agreement_id: UUID | None
    ) -> tuple[list[AmendmentRecord], int]:
        filters = [AmendmentRecord.agreement_id == agreement_id] if agreement_id else []
        total = (
            self._session.scalar(
                select(func.count()).select_from(AmendmentRecord).where(*filters)
            )
            or 0
        )
        records = self._session.scalars(
            select(AmendmentRecord)
            .where(*filters)
            .options(selectinload(AmendmentRecord.agreement))
            .order_by(AmendmentRecord.signed_at.desc(), AmendmentRecord.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(records), total

    def dashboard(self) -> dict[str, Any]:
        municipality_count = self._count(MunicipalityRecord)
        agreement_count = self._count(AgreementRecord)
        active_count = (
            self._session.scalar(
                select(func.count())
                .select_from(AgreementRecord)
                .where(AgreementRecord.status == "ACTIVE")
            )
            or 0
        )
        import_count = self._count(FileImportRecord)
        invalid_count = (
            self._session.scalar(
                select(func.coalesce(func.sum(FileImportRecord.invalid_records), 0))
            )
            or 0
        )
        agreed = self._sum(AgreementRecord.agreed_amount)
        committed = self._sum(AgreementRecord.committed_amount)
        amendment_delta = self._sum(AmendmentRecord.amount_delta)
        paid = self._sum(TransferRecord.amount, TransferRecord.status == "PAID")
        scheduled = self._sum(
            TransferRecord.amount, TransferRecord.status == "SCHEDULED"
        )
        monthly = self._session.execute(
            select(
                func.to_char(TransferRecord.transfer_date, "YYYY-MM").label("label"),
                func.sum(TransferRecord.amount).label("value"),
            )
            .where(TransferRecord.status == "PAID")
            .group_by("label")
            .order_by("label")
        ).all()
        by_region = self._session.execute(
            select(
                MunicipalityRecord.region.label("label"),
                func.coalesce(func.sum(TransferRecord.amount), 0).label("value"),
            )
            .join(
                AgreementRecord,
                AgreementRecord.municipality_id == MunicipalityRecord.id,
            )
            .join(TransferRecord, TransferRecord.agreement_id == AgreementRecord.id)
            .where(TransferRecord.status == "PAID")
            .group_by(MunicipalityRecord.region)
            .order_by(func.sum(TransferRecord.amount).desc())
        ).all()
        by_status = self._session.execute(
            select(
                AgreementRecord.status.label("label"),
                func.sum(AgreementRecord.agreed_amount).label("value"),
            )
            .group_by(AgreementRecord.status)
            .order_by(AgreementRecord.status)
        ).all()
        top = self._session.execute(
            select(
                MunicipalityRecord.name.label("label"),
                func.sum(TransferRecord.amount).label("value"),
            )
            .join(
                AgreementRecord,
                AgreementRecord.municipality_id == MunicipalityRecord.id,
            )
            .join(TransferRecord, TransferRecord.agreement_id == AgreementRecord.id)
            .where(TransferRecord.status == "PAID")
            .group_by(MunicipalityRecord.name)
            .order_by(func.sum(TransferRecord.amount).desc())
            .limit(10)
        ).all()
        return {
            "municipality_count": municipality_count,
            "agreement_count": agreement_count,
            "active_agreement_count": active_count,
            "import_count": import_count,
            "invalid_record_count": int(invalid_count),
            "agreed_amount": agreed,
            "effective_amount": agreed + amendment_delta,
            "committed_amount": committed,
            "paid_amount": paid,
            "scheduled_amount": scheduled,
            "monthly_paid": self._metrics(monthly),
            "by_region": self._metrics(by_region),
            "by_status": self._metrics(by_status),
            "top_municipalities": self._metrics(top),
        }

    @staticmethod
    def effective_amount(record: AgreementRecord) -> Decimal:
        return record.agreed_amount + sum(
            (item.amount_delta or ZERO for item in record.amendments), ZERO
        )

    @staticmethod
    def paid_amount(record: AgreementRecord) -> Decimal:
        return sum(
            (item.amount for item in record.transfers if item.status == "PAID"), ZERO
        )

    def _assert_agreement_key_available(
        self, agency_id: UUID, municipality_id: UUID, number: str
    ) -> None:
        duplicate = self._session.scalar(
            select(AgreementRecord).where(
                AgreementRecord.agency_id == agency_id,
                AgreementRecord.municipality_id == municipality_id,
                AgreementRecord.agreement_number == number,
            )
        )
        if duplicate is not None:
            raise ResourceConflictError(
                "agreement", "Agreement business key already exists."
            )

    def _assert_transfer_capacity(
        self,
        agreement: AgreementRecord,
        *,
        amount: Decimal,
        status: str,
        exclude_id: UUID | None = None,
    ) -> None:
        if status == "CANCELLED":
            return
        allocated = self._allocated_amount(agreement.id, exclude_id=exclude_id)
        if allocated + amount > self._effective_amount(agreement):
            raise ResourceConflictError(
                "transfer",
                "Active transfers cannot exceed the effective agreement value.",
            )

    def _lock_agreement(self, agreement_id: UUID) -> AgreementRecord:
        """Lock the invariant root before every capacity-affecting mutation.

        PostgreSQL holds this row lock until the request transaction commits or
        rolls back. All writers acquire exactly one agreement lock first, which
        serializes capacity decisions without relying on process-local locks.
        """
        record = self._session.scalar(
            select(AgreementRecord)
            .where(AgreementRecord.id == agreement_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if record is None:
            raise ResourceNotFoundError("agreement", str(agreement_id))
        return record

    def _allocated_amount(
        self, agreement_id: UUID, *, exclude_id: UUID | None = None
    ) -> Decimal:
        filters = [
            TransferRecord.agreement_id == agreement_id,
            TransferRecord.status != "CANCELLED",
        ]
        if exclude_id is not None:
            filters.append(TransferRecord.id != exclude_id)
        return (
            self._session.scalar(
                select(func.coalesce(func.sum(TransferRecord.amount), ZERO)).where(
                    *filters
                )
            )
            or ZERO
        )

    def _effective_amount(
        self, agreement: AgreementRecord, *, agreed_amount: Decimal | None = None
    ) -> Decimal:
        amendment_total = (
            self._session.scalar(
                select(
                    func.coalesce(func.sum(AmendmentRecord.amount_delta), ZERO)
                ).where(AmendmentRecord.agreement_id == agreement.id)
            )
            or ZERO
        )
        return (
            agreed_amount if agreed_amount is not None else agreement.agreed_amount
        ) + amendment_total

    def _assert_agreement_capacity(
        self,
        agreement: AgreementRecord,
        *,
        agreed_amount: Decimal | None = None,
        effective_amount: Decimal | None = None,
        resource: str = "agreement",
    ) -> None:
        available = (
            effective_amount
            if effective_amount is not None
            else self._effective_amount(agreement, agreed_amount=agreed_amount)
        )
        if self._allocated_amount(agreement.id) > available:
            raise ResourceConflictError(
                resource,
                "The effective agreement value cannot be lower than active transfers.",
            )

    def _count(self, model: type[Any]) -> int:
        return int(self._session.scalar(select(func.count()).select_from(model)) or 0)

    def _sum(self, column: Any, *filters: Any) -> Decimal:
        return (
            self._session.scalar(
                select(func.coalesce(func.sum(column), ZERO)).where(*filters)
            )
            or ZERO
        )

    @staticmethod
    def _metrics(rows: list[Any]) -> list[dict[str, Any]]:
        return [{"label": str(row.label), "value": row.value or ZERO} for row in rows]

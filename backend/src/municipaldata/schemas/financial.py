"""Financial-domain HTTP contracts."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AgreementStatus = Literal["PLANNED", "ACTIVE", "COMPLETED", "CANCELLED", "SUSPENDED"]
TransferStatus = Literal["SCHEDULED", "PAID", "CANCELLED"]
AmendmentKind = Literal["VALUE", "TERM", "BOTH"]


def _text(value: str) -> str:
    normalized = " ".join(value.split())
    if not normalized:
        raise ValueError("Value must contain visible characters.")
    return normalized


class AgencyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Z0-9][A-Z0-9_-]*$")
    name: str = Field(min_length=1, max_length=200)
    acronym: str | None = Field(default=None, max_length=30)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _text(value)


class AgencyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=200)
    acronym: str | None = Field(default=None, max_length=30)
    active: bool | None = None

    @model_validator(mode="after")
    def require_change(self) -> "AgencyUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        return self


class AgencyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    acronym: str | None
    active: bool
    synthetic: bool
    created_at: datetime
    updated_at: datetime


class AgencyListResponse(BaseModel):
    items: list[AgencyResponse]
    total: int
    offset: int
    limit: int


class AgreementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    municipality_ibge_code: str = Field(pattern=r"^42\d{5}$")
    agency_id: UUID
    external_id: str | None = Field(default=None, max_length=100)
    agreement_number: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=4000)
    status: AgreementStatus
    planned_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=16, decimal_places=2
    )
    agreed_amount: Decimal = Field(ge=0, max_digits=16, decimal_places=2)
    committed_amount: Decimal = Field(
        default=Decimal("0.00"), ge=0, max_digits=16, decimal_places=2
    )
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_dates(self) -> "AgreementCreate":
        if self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date.")
        return self


class AgreementUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    description: str | None = Field(default=None, min_length=1, max_length=4000)
    status: AgreementStatus | None = None
    planned_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=16, decimal_places=2
    )
    agreed_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=16, decimal_places=2
    )
    committed_amount: Decimal | None = Field(
        default=None, ge=0, max_digits=16, decimal_places=2
    )
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def require_change(self) -> "AgreementUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        return self


class AgreementResponse(BaseModel):
    id: UUID
    municipality_id: UUID
    municipality_ibge_code: str
    municipality_name: str
    agency_id: UUID
    agency_code: str
    agency_name: str
    import_id: UUID | None
    external_id: str | None
    agreement_number: str
    description: str
    status: AgreementStatus
    planned_amount: Decimal | None
    agreed_amount: Decimal
    committed_amount: Decimal
    effective_amount: Decimal
    paid_amount: Decimal
    start_date: date
    end_date: date
    synthetic: bool
    created_at: datetime
    updated_at: datetime


class AgreementListResponse(BaseModel):
    items: list[AgreementResponse]
    total: int
    offset: int
    limit: int


class TransferCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agreement_id: UUID
    transfer_number: str = Field(min_length=1, max_length=100)
    amount: Decimal = Field(gt=0, max_digits=16, decimal_places=2)
    transfer_date: date
    status: TransferStatus
    note: str | None = Field(default=None, max_length=2000)


class TransferUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Decimal | None = Field(default=None, gt=0, max_digits=16, decimal_places=2)
    transfer_date: date | None = None
    status: TransferStatus | None = None
    note: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def require_change(self) -> "TransferUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")
        return self


class TransferResponse(BaseModel):
    id: UUID
    agreement_id: UUID
    agreement_number: str
    municipality_name: str
    transfer_number: str
    amount: Decimal
    transfer_date: date
    status: TransferStatus
    note: str | None
    synthetic: bool
    created_at: datetime
    updated_at: datetime


class TransferListResponse(BaseModel):
    items: list[TransferResponse]
    total: int
    offset: int
    limit: int


class AmendmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agreement_id: UUID
    amendment_number: str = Field(min_length=1, max_length=100)
    kind: AmendmentKind
    amount_delta: Decimal | None = Field(default=None, max_digits=16, decimal_places=2)
    new_end_date: date | None = None
    signed_at: date
    description: str = Field(min_length=1, max_length=4000)

    @model_validator(mode="after")
    def validate_kind(self) -> "AmendmentCreate":
        if self.kind in {"VALUE", "BOTH"} and self.amount_delta is None:
            raise ValueError("amount_delta is required for value amendments.")
        if self.kind in {"TERM", "BOTH"} and self.new_end_date is None:
            raise ValueError("new_end_date is required for term amendments.")
        if self.kind == "VALUE" and self.new_end_date is not None:
            raise ValueError("new_end_date is forbidden for value-only amendments.")
        if self.kind == "TERM" and self.amount_delta is not None:
            raise ValueError("amount_delta is forbidden for term-only amendments.")
        return self


class AmendmentResponse(BaseModel):
    id: UUID
    agreement_id: UUID
    agreement_number: str
    amendment_number: str
    kind: AmendmentKind
    amount_delta: Decimal | None
    new_end_date: date | None
    signed_at: date
    description: str
    synthetic: bool
    created_at: datetime


class AmendmentListResponse(BaseModel):
    items: list[AmendmentResponse]
    total: int
    offset: int
    limit: int


class FinancialMetric(BaseModel):
    label: str
    value: Decimal


class FinancialDashboardResponse(BaseModel):
    municipality_count: int
    agreement_count: int
    active_agreement_count: int
    import_count: int
    invalid_record_count: int
    agreed_amount: Decimal
    effective_amount: Decimal
    committed_amount: Decimal
    paid_amount: Decimal
    scheduled_amount: Decimal
    monthly_paid: list[FinancialMetric]
    by_region: list[FinancialMetric]
    by_status: list[FinancialMetric]
    top_municipalities: list[FinancialMetric]


class HistoryEvent(BaseModel):
    event_type: Literal["AGREEMENT", "TRANSFER", "AMENDMENT"]
    event_date: date
    title: str
    amount: Decimal | None
    status: str | None


class AgreementHistoryResponse(BaseModel):
    agreement_id: UUID
    items: list[HistoryEvent]

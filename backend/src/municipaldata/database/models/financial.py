"""Financial-domain persistence models."""

from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from municipaldata.database.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class AgencyRecord(Base):
    """Demonstration public-administration agency."""

    __tablename__ = "agencies"
    __table_args__ = (
        CheckConstraint("length(trim(code)) > 0", name="code_not_blank"),
        CheckConstraint("length(trim(name)) > 0", name="name_not_blank"),
        Index("ix_agencies_name", "name"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    acronym: Mapped[str | None] = mapped_column(String(30), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    agreements: Mapped[list["AgreementRecord"]] = relationship(back_populates="agency")


class AgreementRecord(Base):
    """Agreement with distinct planned, agreed, and committed amounts."""

    __tablename__ = "agreements"
    __table_args__ = (
        UniqueConstraint(
            "agency_id",
            "municipality_id",
            "agreement_number",
            name="uq_agreements_business_key",
        ),
        CheckConstraint(
            "status IN ('PLANNED', 'ACTIVE', 'COMPLETED', 'CANCELLED', 'SUSPENDED')",
            name="status_allowed",
        ),
        CheckConstraint("end_date >= start_date", name="date_range_valid"),
        CheckConstraint(
            "planned_amount IS NULL OR planned_amount >= 0",
            name="planned_amount_non_negative",
        ),
        CheckConstraint("agreed_amount >= 0", name="agreed_amount_non_negative"),
        CheckConstraint("committed_amount >= 0", name="committed_amount_non_negative"),
        Index("ix_agreements_municipality_status", "municipality_id", "status"),
        Index("ix_agreements_agency_status", "agency_id", "status"),
        Index("ix_agreements_start_end", "start_date", "end_date"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    municipality_id: Mapped[UUID] = mapped_column(
        ForeignKey("municipalities.id", ondelete="RESTRICT"), nullable=False
    )
    agency_id: Mapped[UUID] = mapped_column(
        ForeignKey("agencies.id", ondelete="RESTRICT"), nullable=False
    )
    import_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("file_imports.id", ondelete="SET NULL"), nullable=True
    )
    external_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    agreement_number: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    planned_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(16, 2), nullable=True
    )
    agreed_amount: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    committed_amount: Mapped[Decimal] = mapped_column(
        Numeric(16, 2), nullable=False, default=Decimal("0.00")
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    municipality: Mapped["MunicipalityRecord"] = relationship()  # noqa: F821
    agency: Mapped[AgencyRecord] = relationship(back_populates="agreements")
    transfers: Mapped[list["TransferRecord"]] = relationship(
        back_populates="agreement", cascade="all, delete-orphan"
    )
    amendments: Mapped[list["AmendmentRecord"]] = relationship(
        back_populates="agreement", cascade="all, delete-orphan"
    )


class TransferRecord(Base):
    """One scheduled, paid, or cancelled financial transfer."""

    __tablename__ = "transfers"
    __table_args__ = (
        UniqueConstraint(
            "agreement_id",
            "transfer_number",
            name="uq_transfers_business_key",
        ),
        CheckConstraint("amount > 0", name="amount_positive"),
        CheckConstraint(
            "status IN ('SCHEDULED', 'PAID', 'CANCELLED')",
            name="status_allowed",
        ),
        Index("ix_transfers_date_status", "transfer_date", "status"),
        Index("ix_transfers_agreement_date", "agreement_id", "transfer_date"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    agreement_id: Mapped[UUID] = mapped_column(
        ForeignKey("agreements.id", ondelete="CASCADE"), nullable=False
    )
    transfer_number: Mapped[str] = mapped_column(String(100), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    transfer_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    agreement: Mapped[AgreementRecord] = relationship(back_populates="transfers")


class AmendmentRecord(Base):
    """Value, term, or combined agreement amendment."""

    __tablename__ = "amendments"
    __table_args__ = (
        UniqueConstraint(
            "agreement_id",
            "amendment_number",
            name="uq_amendments_business_key",
        ),
        CheckConstraint("kind IN ('VALUE', 'TERM', 'BOTH')", name="kind_allowed"),
        CheckConstraint(
            "kind = 'TERM' OR amount_delta IS NOT NULL",
            name="value_kind_has_amount",
        ),
        CheckConstraint(
            "kind = 'VALUE' OR new_end_date IS NOT NULL",
            name="term_kind_has_date",
        ),
        CheckConstraint(
            "(kind = 'VALUE' AND amount_delta IS NOT NULL AND new_end_date IS NULL) "
            "OR (kind = 'TERM' AND amount_delta IS NULL AND new_end_date IS NOT NULL) "
            "OR (kind = 'BOTH' AND amount_delta IS NOT NULL AND new_end_date IS NOT NULL)",
            name="fields_match_kind",
        ),
        Index("ix_amendments_agreement_signed_at", "agreement_id", "signed_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    agreement_id: Mapped[UUID] = mapped_column(
        ForeignKey("agreements.id", ondelete="CASCADE"), nullable=False
    )
    amendment_number: Mapped[str] = mapped_column(String(100), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    amount_delta: Mapped[Decimal | None] = mapped_column(Numeric(16, 2), nullable=True)
    new_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    signed_at: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    synthetic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    agreement: Mapped[AgreementRecord] = relationship(back_populates="amendments")

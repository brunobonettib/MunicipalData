"""SQLAlchemy municipality persistence model."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from municipaldata.database.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class MunicipalityRecord(Base):
    """Durable municipality reference data."""

    __tablename__ = "municipalities"
    __table_args__ = (
        CheckConstraint(
            "ibge_code ~ '^42[0-9]{5}$'",
            name="ibge_code_sc_format",
        ),
        CheckConstraint("state = 'SC'", name="state_sc"),
        CheckConstraint(
            "population IS NULL OR population >= 0",
            name="population_non_negative",
        ),
        CheckConstraint(
            "data_source IN ('manual', 'ibge')",
            name="data_source_allowed",
        ),
        Index("ix_municipalities_name", "name"),
        Index("ix_municipalities_region", "region"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    ibge_code: Mapped[str] = mapped_column(String(7), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    region: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(2), nullable=False, default="SC")
    population: Mapped[int | None] = mapped_column(Integer, nullable=True)
    data_source: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="manual",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

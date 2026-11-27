"""Persistence models for file import history and staging."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from municipaldata.database.base import Base


def utc_now() -> datetime:
    return datetime.now(UTC)


class FileImportRecord(Base):
    """One immutable file identity and its latest processing outcome."""

    __tablename__ = "file_imports"
    __table_args__ = (
        CheckConstraint(
            "status IN ('completed', 'completed_with_errors', 'failed')",
            name="status_allowed",
        ),
        CheckConstraint("file_size > 0", name="file_size_positive"),
        CheckConstraint("total_records >= 0", name="total_records_non_negative"),
        CheckConstraint("valid_records >= 0", name="valid_records_non_negative"),
        CheckConstraint("invalid_records >= 0", name="invalid_records_non_negative"),
        CheckConstraint(
            "duplicate_records >= 0",
            name="duplicate_records_non_negative",
        ),
        Index("ix_file_imports_status_created_at", "status", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    total_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    valid_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duplicate_records: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )

    rows: Mapped[list["ImportRowRecord"]] = relationship(
        back_populates="file_import",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    errors: Mapped[list["ImportErrorRecord"]] = relationship(
        back_populates="file_import",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ImportRowRecord(Base):
    """One normalized valid row staged for domain persistence."""

    __tablename__ = "import_rows"
    __table_args__ = (
        Index("ix_import_rows_import_id_source_row", "import_id", "source_row"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    import_id: Mapped[UUID] = mapped_column(
        ForeignKey("file_imports.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    file_import: Mapped[FileImportRecord] = relationship(back_populates="rows")


class ImportErrorRecord(Base):
    """One layout, validation, duplicate, or processing issue."""

    __tablename__ = "import_errors"
    __table_args__ = (
        Index("ix_import_errors_import_id_row_number", "import_id", "row_number"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    import_id: Mapped[UUID] = mapped_column(
        ForeignKey("file_imports.id", ondelete="CASCADE"),
        nullable=False,
    )
    row_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    field: Mapped[str | None] = mapped_column(String(100), nullable=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    file_import: Mapped[FileImportRecord] = relationship(back_populates="errors")

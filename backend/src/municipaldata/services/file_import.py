"""Transactional, idempotent file import use cases."""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from municipaldata.core.exceptions import (
    FileImportNotFoundError,
    ImportFileTooLargeError,
    ImportProcessingError,
    UnsupportedImportFileError,
)
from municipaldata.database.models.file_import import (
    FileImportRecord,
    ImportErrorRecord,
    ImportRowRecord,
)
from municipaldata.etl.contracts import NormalizedAgreement, ProcessingIssue
from municipaldata.etl.processor import AgreementFileProcessor
from municipaldata.etl.readers import TabularReadError


class FileImportService:
    """Validate uploads and atomically persist staging results and history."""

    def __init__(
        self,
        session: Session,
        *,
        max_size_bytes: int,
        max_rows: int,
    ) -> None:
        self._session = session
        self._max_size_bytes = max_size_bytes
        self._processor = AgreementFileProcessor(max_rows=max_rows)

    def process_upload(
        self,
        *,
        file_name: str,
        content: bytes,
    ) -> tuple[FileImportRecord, bool]:
        safe_name = Path(file_name).name[:255]
        if Path(safe_name).suffix.casefold() not in {".csv", ".xlsx"}:
            raise UnsupportedImportFileError()
        if not content:
            raise ImportProcessingError("not-recorded", "The upload is empty.")
        if len(content) > self._max_size_bytes:
            raise ImportFileTooLargeError(self._max_size_bytes)

        file_hash = sha256(content).hexdigest()
        existing = self._session.scalar(
            select(FileImportRecord).where(FileImportRecord.file_hash == file_hash)
        )
        if existing is not None:
            return existing, True

        now = datetime.now(UTC)
        try:
            result = self._processor.process_content(content, safe_name)
        except (TabularReadError, ValueError) as error:
            failed = FileImportRecord(
                file_name=safe_name,
                file_hash=file_hash,
                file_size=len(content),
                status="failed",
                total_records=0,
                valid_records=0,
                invalid_records=0,
                duplicate_records=0,
                created_at=now,
                processed_at=now,
            )
            failed.errors.append(
                ImportErrorRecord(
                    row_number=None,
                    field=None,
                    code="invalid_file",
                    description=str(error),
                )
            )
            self._session.add(failed)
            self._session.commit()
            raise ImportProcessingError(str(failed.id), str(error)) from error

        import_record = FileImportRecord(
            file_name=safe_name,
            file_hash=file_hash,
            file_size=len(content),
            status=("completed_with_errors" if result.issues else "completed"),
            total_records=result.total_records,
            valid_records=result.valid_count,
            invalid_records=result.invalid_count,
            duplicate_records=result.duplicate_count,
            created_at=now,
            processed_at=now,
        )
        import_record.rows.extend(
            ImportRowRecord(
                source_row=record.source_row,
                payload=_serialize_record(record),
            )
            for record in result.valid_records
        )
        import_record.errors.extend(
            ImportErrorRecord(
                row_number=issue.row_number,
                field=issue.field,
                code=issue.code,
                description=issue.message,
            )
            for issue in result.issues
        )
        self._session.add(import_record)
        self._session.flush()
        return import_record, False

    def get(self, import_id: UUID) -> FileImportRecord:
        record = self._session.get(FileImportRecord, import_id)
        if record is None:
            raise FileImportNotFoundError(str(import_id))
        return record

    def list(
        self,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[FileImportRecord], int]:
        total = (
            self._session.scalar(select(func.count()).select_from(FileImportRecord))
            or 0
        )
        records = self._session.scalars(
            select(FileImportRecord)
            .order_by(FileImportRecord.created_at.desc(), FileImportRecord.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(records), total

    def preview(
        self,
        import_id: UUID,
        *,
        row_offset: int,
        row_limit: int,
        issue_offset: int,
        issue_limit: int,
    ) -> tuple[list[ImportRowRecord], list[ImportErrorRecord]]:
        self.get(import_id)
        rows = self._session.scalars(
            select(ImportRowRecord)
            .where(ImportRowRecord.import_id == import_id)
            .order_by(ImportRowRecord.source_row)
            .offset(row_offset)
            .limit(row_limit)
        ).all()
        issues = self._session.scalars(
            select(ImportErrorRecord)
            .where(ImportErrorRecord.import_id == import_id)
            .order_by(
                ImportErrorRecord.row_number.asc().nulls_first(),
                ImportErrorRecord.id,
            )
            .offset(issue_offset)
            .limit(issue_limit)
        ).all()
        return list(rows), list(issues)

    def issues(self, import_id: UUID) -> list[ProcessingIssue]:
        self.get(import_id)
        records = self._session.scalars(
            select(ImportErrorRecord)
            .where(ImportErrorRecord.import_id == import_id)
            .order_by(
                ImportErrorRecord.row_number.asc().nulls_first(),
                ImportErrorRecord.id,
            )
        ).all()
        return [
            ProcessingIssue(
                row_number=record.row_number,
                field=record.field,
                code=record.code,
                message=record.description,
            )
            for record in records
        ]


def _serialize_record(record: NormalizedAgreement) -> dict[str, Any]:
    payload = asdict(record)
    payload["total_amount"] = str(record.total_amount)
    payload["start_date"] = record.start_date.isoformat()
    payload["end_date"] = record.end_date.isoformat()
    payload["business_key"] = list(record.business_key)
    return payload

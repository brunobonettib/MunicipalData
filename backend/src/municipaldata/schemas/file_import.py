"""File import API contracts."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

ImportStatus = Literal["completed", "completed_with_errors", "failed"]


class FileImportResponse(BaseModel):
    """Persistent processing summary."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    file_name: str
    file_hash: str
    file_size: int
    status: ImportStatus
    total_records: int
    valid_records: int
    invalid_records: int
    duplicate_records: int
    created_at: datetime
    processed_at: datetime
    idempotent_replay: bool = False


class FileImportListResponse(BaseModel):
    items: list[FileImportResponse]
    total: int
    offset: int
    limit: int


class ImportPreviewRow(BaseModel):
    source_row: int
    payload: dict[str, Any]


class ImportIssueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    row_number: int | None
    field: str | None
    code: str
    description: str


class ImportPreviewResponse(BaseModel):
    import_id: UUID
    rows: list[ImportPreviewRow]
    issues: list[ImportIssueResponse]
    row_offset: int
    row_limit: int
    issue_offset: int
    issue_limit: int


class ImportPromotionResponse(BaseModel):
    import_id: UUID
    created_agreements: int
    existing_agreements: int

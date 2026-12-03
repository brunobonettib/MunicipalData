"""Safe, idempotent file import HTTP routes."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status

from municipaldata.api.dependencies import (
    MutationAuditorDependency,
    get_file_import_service,
    require_roles,
)
from municipaldata.core.config import get_settings
from municipaldata.etl.reporting import build_issues_csv
from municipaldata.schemas.error import ErrorResponse
from municipaldata.schemas.file_import import (
    FileImportListResponse,
    FileImportResponse,
    ImportIssueResponse,
    ImportPreviewResponse,
    ImportPreviewRow,
    ImportPromotionResponse,
)
from municipaldata.services.file_import import FileImportService

router = APIRouter(
    prefix="/imports",
    tags=["Imports"],
    dependencies=[Depends(require_roles("ADMIN", "ANALYST", "VIEWER"))],
)

FileImportServiceDependency = Annotated[
    FileImportService,
    Depends(get_file_import_service),
]


def _response(record: object, *, replay: bool = False) -> FileImportResponse:
    result = FileImportResponse.model_validate(record)
    return result.model_copy(update={"idempotent_replay": replay})


@router.post(
    "",
    response_model=FileImportResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_413_CONTENT_TOO_LARGE: {"model": ErrorResponse},
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE: {"model": ErrorResponse},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ErrorResponse},
    },
    summary="Process a CSV or XLSX agreement file",
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
async def create_file_import(
    service: FileImportServiceDependency,
    auditor: MutationAuditorDependency,
    response: Response,
    file: Annotated[UploadFile, File(description="CSV or XLSX agreement file")],
) -> FileImportResponse:
    settings = get_settings()
    content = await file.read(settings.max_upload_size_bytes + 1)
    record, replay = service.process_upload(
        file_name=file.filename or "upload",
        content=content,
    )
    if replay:
        response.status_code = status.HTTP_200_OK
    auditor.record(
        "IMPORT_REPLAYED" if replay else "IMPORT_CREATED",
        "file_import",
        str(record.id),
        details={"status": record.status},
    )
    return _response(record, replay=replay)


@router.get(
    "",
    response_model=FileImportListResponse,
    summary="List file import history",
)
def list_file_imports(
    service: FileImportServiceDependency,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> FileImportListResponse:
    records, total = service.list(offset=offset, limit=limit)
    return FileImportListResponse(
        items=[_response(record) for record in records],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get(
    "/{import_id}",
    response_model=FileImportResponse,
    responses={status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}},
    summary="Get one file import",
)
def get_file_import(
    import_id: UUID,
    service: FileImportServiceDependency,
) -> FileImportResponse:
    return _response(service.get(import_id))


@router.get(
    "/{import_id}/preview",
    response_model=ImportPreviewResponse,
    responses={status.HTTP_404_NOT_FOUND: {"model": ErrorResponse}},
    summary="Preview normalized rows and validation issues",
)
def preview_file_import(
    import_id: UUID,
    service: FileImportServiceDependency,
    row_offset: Annotated[int, Query(ge=0)] = 0,
    row_limit: Annotated[int, Query(ge=1, le=100)] = 20,
    issue_offset: Annotated[int, Query(ge=0)] = 0,
    issue_limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> ImportPreviewResponse:
    rows, issues = service.preview(
        import_id,
        row_offset=row_offset,
        row_limit=row_limit,
        issue_offset=issue_offset,
        issue_limit=issue_limit,
    )
    return ImportPreviewResponse(
        import_id=import_id,
        rows=[
            ImportPreviewRow(source_row=row.source_row, payload=row.payload)
            for row in rows
        ],
        issues=[ImportIssueResponse.model_validate(issue) for issue in issues],
        row_offset=row_offset,
        row_limit=row_limit,
        issue_offset=issue_offset,
        issue_limit=issue_limit,
    )


@router.get(
    "/{import_id}/report",
    responses={
        status.HTTP_200_OK: {"content": {"text/csv": {}}},
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
    },
    summary="Download the import issue report",
)
def download_import_report(
    import_id: UUID,
    service: FileImportServiceDependency,
) -> Response:
    content = build_issues_csv(service.issues(import_id))
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="import-{import_id}-issues.csv"'
        },
    )


@router.post(
    "/{import_id}/promote",
    response_model=ImportPromotionResponse,
    responses={
        status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
        status.HTTP_409_CONFLICT: {"model": ErrorResponse},
    },
    summary="Promote accepted rows into financial agreements",
    dependencies=[Depends(require_roles("ADMIN", "ANALYST"))],
)
def promote_file_import(
    import_id: UUID,
    service: FileImportServiceDependency,
    auditor: MutationAuditorDependency,
) -> ImportPromotionResponse:
    created, existing = service.promote(import_id)
    auditor.record(
        "IMPORT_PROMOTED",
        "file_import",
        str(import_id),
        details={"created_agreements": created, "existing_agreements": existing},
    )
    return ImportPromotionResponse(
        import_id=import_id,
        created_agreements=created,
        existing_agreements=existing,
    )

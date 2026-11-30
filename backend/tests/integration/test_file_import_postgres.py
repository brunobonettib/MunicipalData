"""PostgreSQL-backed file import workflow tests."""

from pathlib import Path

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from municipaldata.core.exceptions import ImportFileTooLargeError
from municipaldata.database.models.file_import import FileImportRecord
from municipaldata.main import app
from municipaldata.services.file_import import FileImportService

pytestmark = pytest.mark.integration

SAMPLE_PATH = Path(__file__).parents[3] / "data" / "samples" / "agreements_demo.csv"


def integration_sample() -> bytes:
    """Return the sample with a test-only hash that cannot collide with demo data."""
    return SAMPLE_PATH.read_bytes().replace(b"DEMO-", b"INTEGRATION-")


def test_api_import_is_persistent_idempotent_and_reportable(
    postgres_session: Session,
) -> None:
    content = integration_sample()

    with TestClient(app) as client:
        first = client.post(
            "/api/v1/imports",
            files={"file": ("integration-agreements.csv", content, "text/csv")},
        )
        second = client.post(
            "/api/v1/imports",
            files={"file": ("integration-copy.csv", content, "text/csv")},
        )
        import_id = first.json()["id"]
        history = client.get("/api/v1/imports")
        detail = client.get(f"/api/v1/imports/{import_id}")
        preview = client.get(f"/api/v1/imports/{import_id}/preview")
        report = client.get(f"/api/v1/imports/{import_id}/report")
        promotion = client.post(f"/api/v1/imports/{import_id}/promote")
        repeated_promotion = client.post(f"/api/v1/imports/{import_id}/promote")

    assert first.status_code == status.HTTP_201_CREATED
    assert first.json()["status"] == "completed_with_errors"
    assert first.json()["total_records"] == 13
    assert first.json()["valid_records"] == 3
    assert first.json()["invalid_records"] == 9
    assert first.json()["duplicate_records"] == 1
    assert second.status_code == status.HTTP_200_OK
    assert second.json()["id"] == import_id
    assert second.json()["idempotent_replay"] is True
    assert history.status_code == status.HTTP_200_OK
    assert any(item["id"] == import_id for item in history.json()["items"])
    assert detail.status_code == status.HTTP_200_OK
    assert len(preview.json()["rows"]) == 3
    assert preview.json()["issues"]
    assert report.status_code == status.HTTP_200_OK
    assert report.content.startswith(b"\xef\xbb\xbfrow_number;field;code;message")
    assert promotion.status_code == status.HTTP_200_OK
    assert promotion.json()["created_agreements"] == 3
    assert repeated_promotion.json()["created_agreements"] == 0
    assert repeated_promotion.json()["existing_agreements"] == 3
    assert (
        postgres_session.scalar(
            select(func.count())
            .select_from(FileImportRecord)
            .where(FileImportRecord.file_name.like("integration-%"))
        )
        == 1
    )


def test_corrupt_xlsx_is_audited_before_unprocessable_response(
    postgres_session: Session,
) -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/imports",
            files={
                "file": (
                    "integration-corrupt.xlsx",
                    b"not-a-zip-package",
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )
        history = client.get("/api/v1/imports")

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert response.json()["code"] == "import_processing_failed"
    corrupt_history = next(
        item
        for item in history.json()["items"]
        if item["file_name"] == "integration-corrupt.xlsx"
    )
    assert corrupt_history["status"] == "failed"
    record = postgres_session.scalar(
        select(FileImportRecord).where(
            FileImportRecord.file_name == "integration-corrupt.xlsx"
        )
    )
    assert record is not None
    assert record.errors[0].code == "invalid_file"


def test_size_limit_rejects_before_any_database_write(
    postgres_session: Session,
) -> None:
    service = FileImportService(postgres_session, max_size_bytes=4, max_rows=10)
    count_before = postgres_session.scalar(
        select(func.count()).select_from(FileImportRecord)
    )

    with pytest.raises(ImportFileTooLargeError):
        service.process_upload(file_name="integration-too-large.csv", content=b"12345")

    assert (
        postgres_session.scalar(select(func.count()).select_from(FileImportRecord))
        == count_before
    )


def test_staged_import_can_be_rolled_back_atomically(
    postgres_session: Session,
) -> None:
    service = FileImportService(
        postgres_session,
        max_size_bytes=1024 * 1024,
        max_rows=100,
    )
    count_before = postgres_session.scalar(
        select(func.count()).select_from(FileImportRecord)
    )
    record, replay = service.process_upload(
        file_name="integration-rollback.csv",
        content=integration_sample(),
    )
    assert replay is False
    assert record.id is not None

    postgres_session.rollback()

    assert (
        postgres_session.scalar(select(func.count()).select_from(FileImportRecord))
        == count_before
    )

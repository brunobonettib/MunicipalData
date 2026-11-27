"""PostgreSQL integration fixtures."""

from collections.abc import Iterator

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from municipaldata.database.models.file_import import FileImportRecord
from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.database.session import SessionLocal

SYNTHETIC_IBGE_CODES = ("4299997", "4299998", "4299999")


@pytest.fixture
def postgres_session() -> Iterator[Session]:
    """Return a real PostgreSQL session and clean only synthetic test records."""
    session = SessionLocal()
    try:
        session.execute(text("SELECT 1"))
    except OperationalError:
        session.close()
        pytest.skip("PostgreSQL integration database is unavailable.")

    session.execute(
        delete(MunicipalityRecord).where(
            MunicipalityRecord.ibge_code.in_(SYNTHETIC_IBGE_CODES)
        )
    )
    session.execute(
        delete(FileImportRecord).where(FileImportRecord.file_name.like("integration-%"))
    )
    session.commit()
    try:
        yield session
    finally:
        session.rollback()
        session.execute(
            delete(MunicipalityRecord).where(
                MunicipalityRecord.ibge_code.in_(SYNTHETIC_IBGE_CODES)
            )
        )
        session.execute(
            delete(FileImportRecord).where(
                FileImportRecord.file_name.like("integration-%")
            )
        )
        session.commit()
        session.close()

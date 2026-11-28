"""PostgreSQL integration fixtures."""

from collections.abc import Iterator

import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from municipaldata.database.models.file_import import FileImportRecord
from municipaldata.database.models.financial import AgencyRecord, AgreementRecord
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
    integration_import_ids = select(FileImportRecord.id).where(
        FileImportRecord.file_name.like("integration-%")
    )
    session.execute(
        delete(AgreementRecord).where(
            AgreementRecord.import_id.in_(integration_import_ids)
        )
    )
    session.execute(
        delete(FileImportRecord).where(FileImportRecord.file_name.like("integration-%"))
    )
    session.execute(
        delete(AgencyRecord).where(
            AgencyRecord.code.like("IMP-%"), ~AgencyRecord.agreements.any()
        )
    )
    test_agency_ids = select(AgencyRecord.id).where(AgencyRecord.code.like("TEST-%"))
    session.execute(
        delete(AgreementRecord).where(AgreementRecord.agency_id.in_(test_agency_ids))
    )
    session.execute(delete(AgencyRecord).where(AgencyRecord.code.like("TEST-%")))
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
        integration_import_ids = select(FileImportRecord.id).where(
            FileImportRecord.file_name.like("integration-%")
        )
        session.execute(
            delete(AgreementRecord).where(
                AgreementRecord.import_id.in_(integration_import_ids)
            )
        )
        session.execute(
            delete(FileImportRecord).where(
                FileImportRecord.file_name.like("integration-%")
            )
        )
        session.execute(
            delete(AgencyRecord).where(
                AgencyRecord.code.like("IMP-%"), ~AgencyRecord.agreements.any()
            )
        )
        test_agency_ids = select(AgencyRecord.id).where(
            AgencyRecord.code.like("TEST-%")
        )
        session.execute(
            delete(AgreementRecord).where(
                AgreementRecord.agency_id.in_(test_agency_ids)
            )
        )
        session.execute(delete(AgencyRecord).where(AgencyRecord.code.like("TEST-%")))
        session.commit()
        session.close()

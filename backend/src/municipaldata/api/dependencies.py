"""FastAPI dependency providers."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from municipaldata.core.config import get_settings
from municipaldata.database.session import get_session
from municipaldata.repositories.municipality import SqlAlchemyMunicipalityRepository
from municipaldata.services.file_import import FileImportService
from municipaldata.services.financial import FinancialService
from municipaldata.services.municipality import MunicipalityService

DatabaseSession = Annotated[Session, Depends(get_session)]


def get_municipality_service(session: DatabaseSession) -> MunicipalityService:
    """Build a request-scoped municipality service."""
    return MunicipalityService(SqlAlchemyMunicipalityRepository(session))


def get_file_import_service(session: DatabaseSession) -> FileImportService:
    """Build a request-scoped transactional import service."""
    settings = get_settings()
    return FileImportService(
        session,
        max_size_bytes=settings.max_upload_size_bytes,
        max_rows=settings.max_import_rows,
    )


def get_financial_service(session: DatabaseSession) -> FinancialService:
    """Build a request-scoped financial-domain service."""
    return FinancialService(session)

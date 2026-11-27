"""FastAPI dependency providers."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from municipaldata.database.session import get_session
from municipaldata.repositories.municipality import SqlAlchemyMunicipalityRepository
from municipaldata.services.municipality import MunicipalityService

DatabaseSession = Annotated[Session, Depends(get_session)]


def get_municipality_service(session: DatabaseSession) -> MunicipalityService:
    """Build a request-scoped municipality service."""
    return MunicipalityService(SqlAlchemyMunicipalityRepository(session))

"""FastAPI dependency providers."""

from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from municipaldata.core.config import get_settings
from municipaldata.core.exceptions import AuthenticationError, AuthorizationError
from municipaldata.database.models.security import UserRecord
from municipaldata.database.session import get_session
from municipaldata.repositories.municipality import SqlAlchemyMunicipalityRepository
from municipaldata.services.file_import import FileImportService
from municipaldata.services.financial import FinancialService
from municipaldata.services.municipality import MunicipalityService
from municipaldata.services.security import AuditService, SecurityService

DatabaseSession = Annotated[Session, Depends(get_session)]
bearer_scheme = HTTPBearer(auto_error=False)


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


def get_security_service(session: DatabaseSession) -> SecurityService:
    return SecurityService(session, get_settings())


def get_audit_service(session: DatabaseSession) -> AuditService:
    return AuditService(session)


SecurityServiceDependency = Annotated[SecurityService, Depends(get_security_service)]


def get_current_user(
    request: Request,
    service: SecurityServiceDependency,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> UserRecord:
    if credentials is None or credentials.scheme.casefold() != "bearer":
        raise AuthenticationError("A bearer access token is required.")
    user = service.user_from_token(credentials.credentials)
    request.state.user = user
    return user


CurrentUser = Annotated[UserRecord, Depends(get_current_user)]


def require_roles(*allowed: str):
    def dependency(user: CurrentUser) -> UserRecord:
        if user.role.code not in allowed:
            raise AuthorizationError()
        return user

    return dependency

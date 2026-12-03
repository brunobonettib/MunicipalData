"""FastAPI dependency providers."""

from dataclasses import dataclass
from hmac import compare_digest
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from municipaldata.core.client_ip import resolve_client_ip
from municipaldata.core.config import get_settings
from municipaldata.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    CsrfValidationError,
)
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
AuditServiceDependency = Annotated[AuditService, Depends(get_audit_service)]


def get_current_user(
    request: Request,
    service: SecurityServiceDependency,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> UserRecord:
    if credentials is not None and credentials.scheme.casefold() == "bearer":
        user = service.user_from_token(credentials.credentials)
        request.state.auth_mode = "bearer"
    else:
        settings = get_settings()
        token = request.cookies.get(settings.browser_session_cookie)
        if token is None:
            raise AuthenticationError("A bearer token or browser session is required.")
        csrf_token: str | None = None
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            csrf_cookie = request.cookies.get(settings.browser_csrf_cookie, "")
            csrf_header = request.headers.get("X-CSRF-Token", "")
            if (
                not csrf_cookie
                or not csrf_header
                or not compare_digest(csrf_cookie, csrf_header)
            ):
                raise CsrfValidationError()
            csrf_token = csrf_header
        try:
            user = service.user_from_token(token, expected_csrf_token=csrf_token)
        except AuthenticationError as error:
            if csrf_token is not None:
                raise CsrfValidationError() from error
            raise
        request.state.auth_mode = "cookie"
    request.state.user = user
    return user


CurrentUser = Annotated[UserRecord, Depends(get_current_user)]


@dataclass(slots=True)
class MutationAuditor:
    audit: AuditService
    user: UserRecord
    request: Request

    def record(
        self,
        action: str,
        resource_type: str,
        resource_id: str,
        *,
        details: dict[str, object] | None = None,
    ) -> None:
        settings = get_settings()
        self.audit.record(
            actor_user_id=self.user.id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            request_id=getattr(self.request.state, "request_id", None),
            ip_address=resolve_client_ip(
                self.request, settings.trusted_proxy_network_list
            ),
            details=details,
        )


def get_mutation_auditor(
    request: Request,
    user: CurrentUser,
    audit: AuditServiceDependency,
) -> MutationAuditor:
    return MutationAuditor(audit=audit, user=user, request=request)


MutationAuditorDependency = Annotated[MutationAuditor, Depends(get_mutation_auditor)]


def require_roles(*allowed: str):
    def dependency(user: CurrentUser) -> UserRecord:
        if user.role.code not in allowed:
            raise AuthorizationError()
        return user

    return dependency

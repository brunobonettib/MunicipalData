"""Authentication, user administration, and audit routes."""

from secrets import token_urlsafe
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status
from sqlalchemy import select

from municipaldata.api.dependencies import (
    AuditServiceDependency,
    CurrentUser,
    DatabaseSession,
    MutationAuditorDependency,
    SecurityServiceDependency,
    require_roles,
)
from municipaldata.core.client_ip import resolve_client_ip
from municipaldata.core.config import get_settings
from municipaldata.core.exceptions import AuthenticationError
from municipaldata.core.rate_limit import LoginRateLimiter
from municipaldata.database.models.security import AccessRoleRecord, UserRecord
from municipaldata.schemas.error import ErrorResponse
from municipaldata.schemas.security import (
    AuditEventListResponse,
    AuditEventResponse,
    BrowserSessionResponse,
    LoginRequest,
    RoleResponse,
    TokenResponse,
    UserCreate,
    UserListResponse,
    UserResponse,
    UserUpdate,
)

router = APIRouter(tags=["Security"])
settings = get_settings()
login_limiter = LoginRateLimiter(
    max_attempts=settings.login_max_attempts,
    window_seconds=settings.login_window_seconds,
    max_tracked_keys=settings.login_max_tracked_keys,
)
AdminUser = Annotated[UserRecord, Depends(require_roles("ADMIN"))]
AUTH_ERRORS = {
    status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
    status.HTTP_403_FORBIDDEN: {"model": ErrorResponse},
    status.HTTP_429_TOO_MANY_REQUESTS: {"model": ErrorResponse},
}


def user_response(user: UserRecord) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=RoleResponse.model_validate(user.role),
        active=user.active,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.post("/auth/login", response_model=TokenResponse, responses=AUTH_ERRORS)
def login(
    payload: LoginRequest,
    request: Request,
    service: SecurityServiceDependency,
    audit: AuditServiceDependency,
    session: DatabaseSession,
) -> TokenResponse:
    client_ip = resolve_client_ip(request, settings.trusted_proxy_network_list)
    login_limiter.check(client_ip, payload.email)
    try:
        user = service.authenticate(payload.email, payload.password)
    except AuthenticationError:
        audit.record(
            actor_user_id=None,
            action="AUTH_LOGIN_FAILED",
            resource_type="auth",
            ip_address=client_ip,
            details={"email": payload.email},
        )
        session.commit()
        raise
    login_limiter.reset_after_success(client_ip, payload.email)
    request.state.user = user
    token, seconds = service.create_token(user)
    audit.record(
        actor_user_id=user.id,
        action="AUTH_LOGIN_SUCCEEDED",
        resource_type="auth",
        resource_id=str(user.id),
        ip_address=client_ip,
    )
    return TokenResponse(access_token=token, expires_in=seconds)


@router.post(
    "/auth/browser/login",
    response_model=BrowserSessionResponse,
    responses=AUTH_ERRORS,
)
def browser_login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: SecurityServiceDependency,
    audit: AuditServiceDependency,
    session: DatabaseSession,
) -> BrowserSessionResponse:
    client_ip = resolve_client_ip(request, settings.trusted_proxy_network_list)
    login_limiter.check(client_ip, payload.email)
    try:
        user = service.authenticate(payload.email, payload.password)
    except AuthenticationError:
        audit.record(
            actor_user_id=None,
            action="AUTH_LOGIN_FAILED",
            resource_type="auth",
            ip_address=client_ip,
            details={"email": payload.email, "channel": "browser"},
        )
        session.commit()
        raise
    login_limiter.reset_after_success(client_ip, payload.email)
    csrf_token = token_urlsafe(32)
    token, seconds = service.create_token(user, csrf_token=csrf_token)
    response.set_cookie(
        settings.browser_session_cookie,
        token,
        max_age=seconds,
        httponly=True,
        secure=settings.browser_cookie_secure,
        samesite="lax",
        path="/",
    )
    response.set_cookie(
        settings.browser_csrf_cookie,
        csrf_token,
        max_age=seconds,
        httponly=False,
        secure=settings.browser_cookie_secure,
        samesite="lax",
        path="/",
    )
    request.state.user = user
    audit.record(
        actor_user_id=user.id,
        action="AUTH_LOGIN_SUCCEEDED",
        resource_type="auth",
        resource_id=str(user.id),
        ip_address=client_ip,
        details={"channel": "browser"},
    )
    return BrowserSessionResponse(user=user_response(user))


@router.get("/auth/me", response_model=UserResponse, responses=AUTH_ERRORS)
def current_user(user: CurrentUser) -> UserResponse:
    return user_response(user)


@router.post(
    "/auth/logout", status_code=status.HTTP_204_NO_CONTENT, responses=AUTH_ERRORS
)
def logout(
    user: CurrentUser,
    service: SecurityServiceDependency,
    auditor: MutationAuditorDependency,
) -> Response:
    service.logout(user)
    auditor.record("AUTH_LOGOUT", "user", str(user.id))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(settings.browser_session_cookie, path="/")
    response.delete_cookie(settings.browser_csrf_cookie, path="/")
    return response


@router.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    responses=AUTH_ERRORS | {status.HTTP_409_CONFLICT: {"model": ErrorResponse}},
)
def create_user(
    payload: UserCreate,
    service: SecurityServiceDependency,
    _admin: AdminUser,
    auditor: MutationAuditorDependency,
) -> UserResponse:
    user = service.create_user(**payload.model_dump())
    auditor.record(
        "USER_CREATED", "user", str(user.id), details={"role": user.role.code}
    )
    return user_response(user)


@router.get("/users", response_model=UserListResponse, responses=AUTH_ERRORS)
def list_users(
    service: SecurityServiceDependency,
    _admin: AdminUser,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str | None, Query(min_length=1, max_length=200)] = None,
    role: Literal["ADMIN", "ANALYST", "VIEWER"] | None = None,
) -> UserListResponse:
    users, total = service.list_users(
        offset=offset, limit=limit, search=search, role=role
    )
    return UserListResponse(
        items=[user_response(user) for user in users],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/users/roles", response_model=list[RoleResponse], responses=AUTH_ERRORS)
def list_roles(session: DatabaseSession, _admin: AdminUser) -> list[RoleResponse]:
    roles = session.scalars(
        select(AccessRoleRecord).order_by(AccessRoleRecord.code)
    ).all()
    return [RoleResponse.model_validate(role) for role in roles]


@router.get("/users/{user_id}", response_model=UserResponse, responses=AUTH_ERRORS)
def get_user(
    user_id: UUID, service: SecurityServiceDependency, _admin: AdminUser
) -> UserResponse:
    return user_response(service.get_user(user_id))


@router.patch("/users/{user_id}", response_model=UserResponse, responses=AUTH_ERRORS)
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    service: SecurityServiceDependency,
    _admin: AdminUser,
    auditor: MutationAuditorDependency,
) -> UserResponse:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    user = service.update_user(user_id, changes)
    auditor.record(
        "USER_UPDATED",
        "user",
        str(user.id),
        details={"changed_fields": sorted(changes)},
    )
    return user_response(user)


@router.get(
    "/audit-events", response_model=AuditEventListResponse, responses=AUTH_ERRORS
)
def list_audit_events(
    audit: AuditServiceDependency,
    _admin: AdminUser,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    actor_user_id: UUID | None = None,
    action: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    resource_type: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
) -> AuditEventListResponse:
    events, total = audit.list(
        offset=offset,
        limit=limit,
        actor_user_id=actor_user_id,
        action=action,
        resource_type=resource_type,
    )
    return AuditEventListResponse(
        items=[
            AuditEventResponse(
                id=event.id,
                actor_user_id=event.actor_user_id,
                actor_email=event.actor.email if event.actor else None,
                action=event.action,
                resource_type=event.resource_type,
                resource_id=event.resource_id,
                request_id=event.request_id,
                ip_address=event.ip_address,
                details=event.details,
                created_at=event.created_at,
            )
            for event in events
        ],
        total=total,
        offset=offset,
        limit=limit,
    )

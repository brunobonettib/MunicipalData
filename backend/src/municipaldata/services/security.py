"""Password, JWT, RBAC user management, and audit services."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from hmac import compare_digest
from typing import Any
from uuid import UUID, uuid4

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from municipaldata.core.config import Settings
from municipaldata.core.exceptions import (
    AuthenticationError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from municipaldata.database.models.security import (
    AccessRoleRecord,
    AuditEventRecord,
    UserRecord,
    utc_now,
)

password_hash = PasswordHash.recommended()


class SecurityService:
    def __init__(self, session: Session, settings: Settings) -> None:
        self._session = session
        self._settings = settings

    def authenticate(self, email: str, password: str) -> UserRecord:
        user = self._session.scalar(
            select(UserRecord)
            .where(UserRecord.email == email)
            .options(selectinload(UserRecord.role))
        )
        if user is None or not password_hash.verify(password, user.password_hash):
            raise AuthenticationError()
        if not user.active:
            raise AuthenticationError("This user account is inactive.")
        user.last_login_at = utc_now()
        self._session.flush()
        return user

    def create_token(
        self, user: UserRecord, *, csrf_token: str | None = None
    ) -> tuple[str, int]:
        now = datetime.now(UTC)
        seconds = self._settings.jwt_access_minutes * 60
        payload = {
            "sub": str(user.id),
            "role": user.role.code,
            "ver": user.token_version,
            "iat": now,
            "exp": now + timedelta(seconds=seconds),
            "jti": str(uuid4()),
        }
        if csrf_token is not None:
            payload["csrf"] = sha256(csrf_token.encode("utf-8")).hexdigest()
        token = jwt.encode(
            payload,
            self._settings.jwt_secret,
            algorithm=self._settings.jwt_algorithm,
        )
        return token, seconds

    def user_from_token(
        self, token: str, *, expected_csrf_token: str | None = None
    ) -> UserRecord:
        try:
            payload = jwt.decode(
                token,
                self._settings.jwt_secret,
                algorithms=[self._settings.jwt_algorithm],
                options={"require": ["sub", "exp", "iat", "ver"]},
            )
            user_id = UUID(payload["sub"])
            token_version = int(payload["ver"])
            if expected_csrf_token is not None:
                expected_hash = sha256(expected_csrf_token.encode("utf-8")).hexdigest()
                if not compare_digest(str(payload.get("csrf", "")), expected_hash):
                    raise AuthenticationError(
                        "The browser session CSRF token is invalid."
                    )
        except (InvalidTokenError, KeyError, TypeError, ValueError) as error:
            raise AuthenticationError() from error
        user = self._session.scalar(
            select(UserRecord)
            .where(UserRecord.id == user_id)
            .options(selectinload(UserRecord.role))
        )
        if user is None or not user.active or user.token_version != token_version:
            raise AuthenticationError()
        return user

    def logout(self, user: UserRecord) -> None:
        user.token_version += 1
        user.updated_at = utc_now()
        self._session.flush()

    def create_user(self, **values: Any) -> UserRecord:
        if self._session.scalar(
            select(UserRecord).where(UserRecord.email == values["email"])
        ):
            raise ResourceConflictError("user", "E-mail is already registered.")
        role = self._get_role(values.pop("role"))
        password = values.pop("password")
        user = UserRecord(
            **values,
            role_id=role.id,
            password_hash=password_hash.hash(password),
            active=True,
        )
        self._session.add(user)
        self._session.flush()
        return self.get_user(user.id)

    def get_user(self, user_id: UUID) -> UserRecord:
        user = self._session.scalar(
            select(UserRecord)
            .where(UserRecord.id == user_id)
            .options(selectinload(UserRecord.role))
        )
        if user is None:
            raise ResourceNotFoundError("user", str(user_id))
        return user

    def list_users(
        self, *, offset: int, limit: int, search: str | None, role: str | None
    ) -> tuple[list[UserRecord], int]:
        filters = []
        statement = select(UserRecord).join(UserRecord.role)
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    UserRecord.email.ilike(pattern), UserRecord.full_name.ilike(pattern)
                )
            )
        if role:
            filters.append(AccessRoleRecord.code == role)
        statement = statement.where(*filters)
        total = (
            self._session.scalar(select(func.count()).select_from(statement.subquery()))
            or 0
        )
        users = self._session.scalars(
            statement.options(selectinload(UserRecord.role))
            .order_by(UserRecord.full_name, UserRecord.id)
            .offset(offset)
            .limit(limit)
        ).all()
        return list(users), total

    def update_user(self, user_id: UUID, changes: dict[str, Any]) -> UserRecord:
        user = self.get_user(user_id)
        if {"role", "active"} & changes.keys():
            active_admins = list(
                self._session.scalars(
                    select(UserRecord)
                    .join(UserRecord.role)
                    .where(
                        AccessRoleRecord.code == "ADMIN",
                        UserRecord.active.is_(True),
                    )
                    .order_by(UserRecord.id)
                    .with_for_update()
                    .execution_options(populate_existing=True)
                )
            )
            self._session.refresh(user, attribute_names=["active", "role_id"])
            removes_active_admin = user.id in {
                admin.id for admin in active_admins
            } and (
                changes.get("active") is False
                or ("role" in changes and changes["role"] != "ADMIN")
            )
            if removes_active_admin and len(active_admins) <= 1:
                raise ResourceConflictError(
                    "user", "The final active administrator cannot be removed."
                )
        if "role" in changes:
            user.role_id = self._get_role(changes.pop("role")).id
        if "password" in changes:
            user.password_hash = password_hash.hash(changes.pop("password"))
            user.token_version += 1
        if changes.get("active") is False and user.active:
            user.token_version += 1
        for field, value in changes.items():
            setattr(user, field, value)
        user.updated_at = utc_now()
        self._session.flush()
        return self.get_user(user.id)

    def _get_role(self, code: str) -> AccessRoleRecord:
        role = self._session.scalar(
            select(AccessRoleRecord).where(AccessRoleRecord.code == code)
        )
        if role is None:
            raise ResourceNotFoundError("access_role", code)
        return role


class AuditService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def record(
        self,
        *,
        actor_user_id: UUID | None,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        request_id: str | None = None,
        ip_address: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> AuditEventRecord:
        event = AuditEventRecord(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            request_id=request_id,
            ip_address=ip_address,
            details=details or {},
        )
        self._session.add(event)
        self._session.flush()
        return event

    def list(
        self,
        *,
        offset: int,
        limit: int,
        actor_user_id: UUID | None,
        action: str | None,
        resource_type: str | None,
    ) -> tuple[list[AuditEventRecord], int]:
        filters = []
        if actor_user_id:
            filters.append(AuditEventRecord.actor_user_id == actor_user_id)
        if action:
            filters.append(AuditEventRecord.action == action)
        if resource_type:
            filters.append(AuditEventRecord.resource_type == resource_type)
        total = (
            self._session.scalar(
                select(func.count()).select_from(AuditEventRecord).where(*filters)
            )
            or 0
        )
        events = self._session.scalars(
            select(AuditEventRecord)
            .where(*filters)
            .options(selectinload(AuditEventRecord.actor))
            .order_by(AuditEventRecord.created_at.desc(), AuditEventRecord.id.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(events), total

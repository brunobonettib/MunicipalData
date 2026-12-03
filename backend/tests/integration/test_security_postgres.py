"""Authentication, RBAC, token revocation, and audit integration tests."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from municipaldata.api.dependencies import get_current_user
from municipaldata.core.config import get_settings
from municipaldata.core.exceptions import ResourceConflictError
from municipaldata.database.models.security import AccessRoleRecord, UserRecord
from municipaldata.database.session import SessionLocal
from municipaldata.main import app
from municipaldata.services.security import SecurityService

pytestmark = pytest.mark.integration
PASSWORD = "SecureTest123!"


def _create_user(session: Session, *, email: str, role: str, name: str) -> UserRecord:
    user = SecurityService(session, get_settings()).create_user(
        email=email,
        full_name=name,
        password=PASSWORD,
        role=role,
    )
    session.commit()
    return user


def _login(client: TestClient, email: str, password: str = PASSWORD) -> str:
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == status.HTTP_200_OK
    return response.json()["access_token"]


def test_login_logout_argon2_and_failed_login_audit(
    postgres_session: Session,
) -> None:
    user = _create_user(
        postgres_session,
        email="admin@test.invalid",
        role="ADMIN",
        name="Test Administrator",
    )
    override = app.dependency_overrides.pop(get_current_user)
    try:
        with TestClient(app) as client:
            failed = client.post(
                "/api/v1/auth/login",
                json={"email": user.email, "password": "wrong-password"},
            )
            token = _login(client, user.email)
            headers = {"Authorization": f"Bearer {token}"}
            me = client.get("/api/v1/auth/me", headers=headers)
            logout = client.post("/api/v1/auth/logout", headers=headers)
            revoked = client.get("/api/v1/auth/me", headers=headers)
    finally:
        app.dependency_overrides[get_current_user] = override

    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash
    assert failed.status_code == status.HTTP_401_UNAUTHORIZED
    assert failed.json()["code"] == "authentication_failed"
    assert me.status_code == status.HTTP_200_OK
    assert me.json()["role"]["code"] == "ADMIN"
    assert logout.status_code == status.HTTP_204_NO_CONTENT
    assert revoked.status_code == status.HTTP_401_UNAUTHORIZED


def test_rbac_enforces_viewer_analyst_and_admin_boundaries(
    postgres_session: Session,
) -> None:
    admin = _create_user(
        postgres_session,
        email="admin-rbac@test.invalid",
        role="ADMIN",
        name="RBAC Administrator",
    )
    analyst = _create_user(
        postgres_session,
        email="analyst@test.invalid",
        role="ANALYST",
        name="RBAC Analyst",
    )
    viewer = _create_user(
        postgres_session,
        email="viewer@test.invalid",
        role="VIEWER",
        name="RBAC Viewer",
    )
    override = app.dependency_overrides.pop(get_current_user)
    try:
        with TestClient(app) as client:
            viewer_token = _login(client, viewer.email)
            analyst_token = _login(client, analyst.email)
            admin_token = _login(client, admin.email)
            viewer_headers = {"Authorization": f"Bearer {viewer_token}"}
            analyst_headers = {"Authorization": f"Bearer {analyst_token}"}
            admin_headers = {"Authorization": f"Bearer {admin_token}"}

            viewer_dashboard = client.get(
                "/api/v1/financial/dashboard", headers=viewer_headers
            )
            viewer_write = client.post(
                "/api/v1/agencies",
                headers=viewer_headers,
                json={"code": "TEST-SEC-AGENCY", "name": "Viewer cannot create"},
            )
            analyst_write = client.post(
                "/api/v1/agencies",
                headers=analyst_headers,
                json={
                    "code": "TEST-SEC-AGENCY",
                    "name": "Agência sintética de segurança",
                },
            )
            analyst_users = client.get("/api/v1/users", headers=analyst_headers)
            admin_users = client.get("/api/v1/users", headers=admin_headers)
            audit = client.get("/api/v1/audit-events", headers=admin_headers)
    finally:
        app.dependency_overrides[get_current_user] = override

    assert viewer_dashboard.status_code == status.HTTP_200_OK
    assert viewer_write.status_code == status.HTTP_403_FORBIDDEN
    assert analyst_write.status_code == status.HTTP_201_CREATED
    assert analyst_users.status_code == status.HTTP_403_FORBIDDEN
    assert admin_users.status_code == status.HTTP_200_OK
    assert admin_users.json()["total"] >= 3
    assert audit.status_code == status.HTTP_200_OK
    assert audit.json()["total"] >= 4
    assert postgres_session.scalar(
        select(UserRecord).where(UserRecord.email == viewer.email)
    )


def test_browser_cookie_session_requires_csrf_and_revokes_on_logout(
    postgres_session: Session,
) -> None:
    suffix = uuid4().hex
    user = _create_user(
        postgres_session,
        email=f"browser-admin-{suffix}@test.invalid",
        role="ADMIN",
        name="Browser Administrator",
    )
    override = app.dependency_overrides.pop(get_current_user)
    try:
        with TestClient(app) as client:
            login = client.post(
                "/api/v1/auth/browser/login",
                json={"email": user.email, "password": PASSWORD},
            )
            csrf_token = client.cookies.get("municipaldata_csrf")
            me = client.get("/api/v1/auth/me")
            rejected = client.post(
                "/api/v1/agencies",
                json={"code": f"CSRF-{suffix[:10].upper()}", "name": "Rejected"},
            )
            accepted = client.post(
                "/api/v1/agencies",
                headers={"X-CSRF-Token": csrf_token or ""},
                json={
                    "code": f"CSRF-{suffix[:10].upper()}",
                    "name": f"CSRF protected agency {suffix}",
                },
            )
            logout = client.post(
                "/api/v1/auth/logout",
                headers={"X-CSRF-Token": csrf_token or ""},
            )
            revoked = client.get("/api/v1/auth/me")
    finally:
        app.dependency_overrides[get_current_user] = override

    assert login.status_code == status.HTTP_200_OK
    assert "access_token" not in login.text
    assert "HttpOnly" in login.headers["set-cookie"]
    assert csrf_token
    assert me.status_code == status.HTTP_200_OK
    assert rejected.status_code == status.HTTP_403_FORBIDDEN
    assert rejected.json()["code"] == "csrf_validation_failed"
    assert accepted.status_code == status.HTTP_201_CREATED
    assert logout.status_code == status.HTTP_204_NO_CONTENT
    assert revoked.status_code == status.HTTP_401_UNAUTHORIZED


def test_final_active_admin_cannot_be_removed(postgres_session: Session) -> None:
    existing_admins = postgres_session.scalar(
        select(func.count())
        .select_from(UserRecord)
        .join(UserRecord.role)
        .where(AccessRoleRecord.code == "ADMIN", UserRecord.active.is_(True))
    )
    if existing_admins:
        pytest.skip("This invariant test requires an otherwise empty test user table.")
    admin = _create_user(
        postgres_session,
        email=f"sole-admin-{uuid4().hex}@test.invalid",
        role="ADMIN",
        name="Sole test administrator",
    )
    with pytest.raises(ResourceConflictError):
        SecurityService(postgres_session, get_settings()).update_user(
            admin.id, {"active": False}
        )


def test_concurrent_admin_removal_preserves_one_admin(
    postgres_session: Session,
) -> None:
    existing_admins = postgres_session.scalar(
        select(func.count())
        .select_from(UserRecord)
        .join(UserRecord.role)
        .where(AccessRoleRecord.code == "ADMIN", UserRecord.active.is_(True))
    )
    if existing_admins:
        pytest.skip("This concurrency test requires an empty test user table.")
    suffix = uuid4().hex
    admins = [
        _create_user(
            postgres_session,
            email=f"concurrent-admin-{index}-{suffix}@test.invalid",
            role="ADMIN",
            name=f"Concurrent administrator {index}",
        )
        for index in range(2)
    ]
    barrier = Barrier(2)

    def deactivate(user_id: UUID) -> str:
        with SessionLocal() as session:
            barrier.wait(timeout=5)
            try:
                SecurityService(session, get_settings()).update_user(
                    user_id, {"active": False}
                )
                session.commit()
                return "committed"
            except ResourceConflictError:
                session.rollback()
                return "rejected"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(deactivate, [admin.id for admin in admins]))

    active_count = postgres_session.scalar(
        select(UserRecord)
        .join(UserRecord.role)
        .where(
            AccessRoleRecord.code == "ADMIN",
            UserRecord.active.is_(True),
        )
        .with_only_columns(func.count())
    )
    assert sorted(results) == ["committed", "rejected"]
    assert active_count == 1

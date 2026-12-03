"""PostgreSQL integration fixtures isolated from demonstration data."""

import os
from collections.abc import Iterator
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import delete, inspect, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from municipaldata.api.dependencies import get_current_user
from municipaldata.database.models.file_import import FileImportRecord
from municipaldata.database.models.financial import (
    AgencyRecord,
    AgreementRecord,
    AmendmentRecord,
    TransferRecord,
)
from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.database.models.security import (
    AccessRoleRecord,
    AuditEventRecord,
    UserRecord,
)
from municipaldata.database.models.system import SeedMarkerRecord
from municipaldata.database.session import SessionLocal
from municipaldata.main import app

_TRACKED_MODELS = (
    SeedMarkerRecord,
    AuditEventRecord,
    TransferRecord,
    AmendmentRecord,
    AgreementRecord,
    FileImportRecord,
    UserRecord,
    AgencyRecord,
    MunicipalityRecord,
)


def _assert_isolated_test_database(session: Session) -> None:
    database_name = session.scalar(text("SELECT current_database()"))
    explicitly_enabled = (
        os.environ.get("MUNICIPALDATA_ALLOW_TEST_DATABASE", "").casefold() == "true"
    )
    if not explicitly_enabled or not str(database_name).endswith("_test"):
        pytest.fail(
            "PostgreSQL integration tests require an explicitly enabled database "
            "whose name ends with '_test'. Set MUNICIPALDATA_ALLOW_TEST_DATABASE=true "
            "and point MUNICIPALDATA_DATABASE_URL to the isolated test database."
        )


def _snapshot_ids(session: Session) -> dict[type[object], set[object]]:
    return {
        model: set(session.scalars(select(inspect(model).primary_key[0])))
        for model in _TRACKED_MODELS
    }


def _remove_only_new_records(
    session: Session,
    baseline: dict[type[object], set[object]],
) -> None:
    for model in _TRACKED_MODELS:
        identifiers = baseline[model]
        identifier_column = inspect(model).primary_key[0]
        statement = delete(model)
        if identifiers:
            statement = statement.where(identifier_column.not_in(identifiers))
        session.execute(statement)


@pytest.fixture
def postgres_session() -> Iterator[Session]:
    """Return a real isolated session and remove only rows created by the test."""
    session = SessionLocal()
    try:
        session.execute(text("SELECT 1"))
    except OperationalError:
        session.close()
        pytest.skip("PostgreSQL integration database is unavailable.")

    _assert_isolated_test_database(session)
    baseline = _snapshot_ids(session)
    actor_id = uuid4()
    viewer_role = session.scalar(
        select(AccessRoleRecord).where(AccessRoleRecord.code == "VIEWER")
    )
    assert viewer_role is not None
    session.add(
        UserRecord(
            id=actor_id,
            role_id=viewer_role.id,
            email=f"fixture-actor-{actor_id}@test.invalid",
            full_name="Integration fixture actor",
            password_hash="not-used-for-authentication",
            active=True,
        )
    )
    session.commit()
    test_user = SimpleNamespace(
        id=actor_id, role=SimpleNamespace(code="ADMIN"), active=True
    )
    app.dependency_overrides[get_current_user] = lambda: test_user
    try:
        yield session
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        session.rollback()
        _remove_only_new_records(session, baseline)
        session.commit()
        session.close()

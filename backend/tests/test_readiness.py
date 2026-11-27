"""Tests for the dependency readiness endpoint."""

from collections.abc import Iterator

from fastapi import status
from fastapi.testclient import TestClient

from municipaldata.database.session import get_session
from municipaldata.main import app


class AvailableSession:
    def execute(self, _statement: object) -> None:
        return None


def available_session() -> Iterator[AvailableSession]:
    yield AvailableSession()


def test_readiness_returns_ready_when_database_responds() -> None:
    app.dependency_overrides[get_session] = available_session
    try:
        with TestClient(app) as client:
            response = client.get("/ready")
    finally:
        app.dependency_overrides.pop(get_session, None)

    assert response.status_code == status.HTTP_200_OK
    assert response.json() == {"status": "ready", "database": "available"}

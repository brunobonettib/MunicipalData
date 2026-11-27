"""Tests for the API health endpoint."""

from fastapi.testclient import TestClient

from municipaldata.main import app

client = TestClient(app)


def test_health_returns_service_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "MunicipalData API",
    }

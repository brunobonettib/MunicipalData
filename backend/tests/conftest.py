"""Shared test fixtures."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from municipaldata.api.dependencies import get_municipality_service
from municipaldata.main import app
from municipaldata.services.municipality import MunicipalityService
from tests.fakes import FakeMunicipalityRepository


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide an API client with isolated in-memory municipality state."""
    service = MunicipalityService(FakeMunicipalityRepository())
    app.dependency_overrides[get_municipality_service] = lambda: service

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_municipality_service, None)

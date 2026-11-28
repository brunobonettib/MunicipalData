"""Shared test fixtures."""

from collections.abc import Iterator
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from municipaldata.api.dependencies import get_current_user, get_municipality_service
from municipaldata.main import app
from municipaldata.services.municipality import MunicipalityService
from tests.fakes import FakeMunicipalityRepository


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide an API client with isolated in-memory municipality state."""
    service = MunicipalityService(FakeMunicipalityRepository())
    app.dependency_overrides[get_municipality_service] = lambda: service
    test_user = SimpleNamespace(
        id=uuid4(), role=SimpleNamespace(code="ADMIN"), active=True
    )
    app.dependency_overrides[get_current_user] = lambda: test_user

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_municipality_service, None)
    app.dependency_overrides.pop(get_current_user, None)

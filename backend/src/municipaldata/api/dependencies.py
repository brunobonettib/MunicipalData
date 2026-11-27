"""FastAPI dependency providers."""

from municipaldata.repositories.municipality import InMemoryMunicipalityRepository
from municipaldata.services.municipality import MunicipalityService

_municipality_repository = InMemoryMunicipalityRepository()
_municipality_service = MunicipalityService(_municipality_repository)


def get_municipality_service() -> MunicipalityService:
    """Return the current municipality application service."""
    return _municipality_service

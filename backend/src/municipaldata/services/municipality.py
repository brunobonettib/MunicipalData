"""Municipality use cases and business rules."""

from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from municipaldata.core.exceptions import (
    MunicipalityAlreadyExistsError,
    MunicipalityNotFoundError,
)
from municipaldata.models.municipality import Municipality
from municipaldata.repositories.municipality import (
    MunicipalityRepository,
    MunicipalitySortField,
    SortOrder,
)

_UPDATABLE_FIELDS = frozenset({"name", "region", "population"})


class MunicipalityService:
    """Coordinate municipality rules independently from the HTTP layer."""

    def __init__(self, repository: MunicipalityRepository) -> None:
        self._repository = repository

    def create(
        self,
        *,
        ibge_code: str,
        name: str,
        region: str,
        population: int | None,
        data_source: str = "manual",
    ) -> Municipality:
        now = datetime.now(UTC)
        municipality = Municipality(
            id=uuid4(),
            ibge_code=ibge_code,
            name=name,
            region=region,
            state="SC",
            population=population,
            data_source=data_source,
            created_at=now,
            updated_at=now,
        )
        if not self._repository.add(municipality):
            raise MunicipalityAlreadyExistsError(ibge_code)
        return municipality

    def list(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None = None,
        region: str | None = None,
        sort_by: MunicipalitySortField = "name",
        sort_order: SortOrder = "asc",
    ) -> tuple[list[Municipality], int]:
        return self._repository.list(
            offset=offset,
            limit=limit,
            search=search,
            region=region,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    def get_by_ibge_code(self, ibge_code: str) -> Municipality:
        municipality = self._repository.get_by_ibge_code(ibge_code)
        if municipality is None:
            raise MunicipalityNotFoundError(ibge_code)
        return municipality

    def update(
        self,
        ibge_code: str,
        *,
        changes: Mapping[str, object],
    ) -> Municipality:
        unsupported_fields = changes.keys() - _UPDATABLE_FIELDS
        if unsupported_fields:
            fields = ", ".join(sorted(unsupported_fields))
            raise ValueError(f"Unsupported municipality fields: {fields}.")

        current = self.get_by_ibge_code(ibge_code)
        updated = replace(current, **changes, updated_at=datetime.now(UTC))
        if not self._repository.replace(updated, changes):
            raise MunicipalityNotFoundError(ibge_code)
        return updated

    def delete(self, ibge_code: str) -> None:
        if not self._repository.delete(ibge_code):
            raise MunicipalityNotFoundError(ibge_code)

"""Municipality repository contract and SQLAlchemy implementation."""

from collections.abc import Mapping
from typing import Literal, Protocol

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.models.municipality import Municipality

MunicipalitySortField = Literal["name", "ibge_code", "population"]
SortOrder = Literal["asc", "desc"]


class MunicipalityRepository(Protocol):
    """Persistence operations required by municipality use cases."""

    def add(self, municipality: Municipality) -> bool: ...

    def get_by_ibge_code(self, ibge_code: str) -> Municipality | None: ...

    def list(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None,
        region: str | None,
        sort_by: MunicipalitySortField,
        sort_order: SortOrder,
    ) -> tuple[list[Municipality], int]: ...

    def replace(
        self,
        municipality: Municipality,
        changes: Mapping[str, object],
    ) -> bool: ...

    def delete(self, ibge_code: str) -> bool: ...


def _to_domain(record: MunicipalityRecord) -> Municipality:
    return Municipality(
        id=record.id,
        ibge_code=record.ibge_code,
        name=record.name,
        region=record.region,
        state=record.state,
        population=record.population,
        data_source=record.data_source,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


class SqlAlchemyMunicipalityRepository:
    """Store municipalities in PostgreSQL through SQLAlchemy 2.x."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, municipality: Municipality) -> bool:
        record = MunicipalityRecord(
            id=municipality.id,
            ibge_code=municipality.ibge_code,
            name=municipality.name,
            region=municipality.region,
            state=municipality.state,
            population=municipality.population,
            data_source=municipality.data_source,
            created_at=municipality.created_at,
            updated_at=municipality.updated_at,
        )
        self._session.add(record)
        try:
            self._session.flush()
        except IntegrityError:
            self._session.rollback()
            return False
        return True

    def get_by_ibge_code(self, ibge_code: str) -> Municipality | None:
        record = self._session.scalar(
            select(MunicipalityRecord).where(MunicipalityRecord.ibge_code == ibge_code)
        )
        return _to_domain(record) if record is not None else None

    def list(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None,
        region: str | None,
        sort_by: MunicipalitySortField,
        sort_order: SortOrder,
    ) -> tuple[list[Municipality], int]:
        filters = []
        if search:
            pattern = f"%{search}%"
            filters.append(
                or_(
                    func.unaccent(MunicipalityRecord.name).ilike(
                        func.unaccent(pattern)
                    ),
                    MunicipalityRecord.ibge_code.ilike(pattern),
                )
            )
        if region:
            filters.append(MunicipalityRecord.region == region)

        count_statement = select(func.count()).select_from(MunicipalityRecord)
        statement = select(MunicipalityRecord)
        if filters:
            count_statement = count_statement.where(*filters)
            statement = statement.where(*filters)

        sort_columns = {
            "name": MunicipalityRecord.name,
            "ibge_code": MunicipalityRecord.ibge_code,
            "population": MunicipalityRecord.population,
        }
        ordering = asc if sort_order == "asc" else desc
        statement = statement.order_by(
            ordering(sort_columns[sort_by]).nulls_last(),
            MunicipalityRecord.ibge_code.asc(),
        )
        statement = statement.offset(offset).limit(limit)

        total = self._session.scalar(count_statement) or 0
        records = self._session.scalars(statement).all()
        return [_to_domain(record) for record in records], total

    def replace(
        self,
        municipality: Municipality,
        changes: Mapping[str, object],
    ) -> bool:
        record = self._session.scalar(
            select(MunicipalityRecord).where(
                MunicipalityRecord.ibge_code == municipality.ibge_code
            )
        )
        if record is None:
            return False
        for field_name, value in changes.items():
            setattr(record, field_name, value)
        record.updated_at = municipality.updated_at
        self._session.flush()
        return True

    def delete(self, ibge_code: str) -> bool:
        record = self._session.scalar(
            select(MunicipalityRecord).where(MunicipalityRecord.ibge_code == ibge_code)
        )
        if record is None:
            return False
        self._session.delete(record)
        self._session.flush()
        return True

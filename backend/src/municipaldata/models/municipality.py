"""Municipality domain model."""

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Municipality:
    """A municipality independent of HTTP and persistence frameworks."""

    id: UUID
    ibge_code: str
    name: str
    region: str
    state: str
    population: int | None
    data_source: str
    created_at: datetime
    updated_at: datetime

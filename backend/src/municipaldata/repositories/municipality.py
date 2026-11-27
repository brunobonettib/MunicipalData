"""Temporary in-memory municipality repository."""

from threading import RLock

from municipaldata.models.municipality import Municipality


class InMemoryMunicipalityRepository:
    """Store municipalities for the current process lifetime only."""

    def __init__(self) -> None:
        self._items: dict[str, Municipality] = {}
        self._lock = RLock()

    def add(self, municipality: Municipality) -> bool:
        with self._lock:
            if municipality.ibge_code in self._items:
                return False
            self._items[municipality.ibge_code] = municipality
            return True

    def get_by_ibge_code(self, ibge_code: str) -> Municipality | None:
        with self._lock:
            return self._items.get(ibge_code)

    def list(self, *, offset: int, limit: int) -> tuple[list[Municipality], int]:
        with self._lock:
            ordered = sorted(
                self._items.values(),
                key=lambda municipality: (
                    municipality.name.casefold(),
                    municipality.ibge_code,
                ),
            )
            return ordered[offset : offset + limit], len(ordered)

    def replace(self, municipality: Municipality) -> bool:
        with self._lock:
            if municipality.ibge_code not in self._items:
                return False
            self._items[municipality.ibge_code] = municipality
            return True

    def delete(self, ibge_code: str) -> bool:
        with self._lock:
            return self._items.pop(ibge_code, None) is not None

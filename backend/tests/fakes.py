"""In-memory test doubles for repository contracts."""

from collections.abc import Mapping
from unicodedata import combining, normalize

from municipaldata.models.municipality import Municipality
from municipaldata.repositories.municipality import MunicipalitySortField, SortOrder


class FakeMunicipalityRepository:
    """Isolated repository used only by unit and API contract tests."""

    def __init__(self) -> None:
        self._items: dict[str, Municipality] = {}

    def add(self, municipality: Municipality) -> bool:
        if municipality.ibge_code in self._items:
            return False
        self._items[municipality.ibge_code] = municipality
        return True

    def get_by_ibge_code(self, ibge_code: str) -> Municipality | None:
        return self._items.get(ibge_code)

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
        items = list(self._items.values())
        if search:
            normalized_search = _search_text(search)
            items = [
                item
                for item in items
                if normalized_search in _search_text(item.name)
                or normalized_search in item.ibge_code
            ]
        if region:
            items = [item for item in items if item.region == region]

        reverse = sort_order == "desc"
        if sort_by == "population":
            populated = [item for item in items if item.population is not None]
            without_population = [item for item in items if item.population is None]
            populated.sort(
                key=lambda item: (item.population, item.ibge_code),
                reverse=reverse,
            )
            items = populated + without_population
        else:
            items.sort(
                key=lambda item: (
                    getattr(item, sort_by).casefold(),
                    item.ibge_code,
                ),
                reverse=reverse,
            )
        return items[offset : offset + limit], len(items)

    def replace(
        self,
        municipality: Municipality,
        _changes: Mapping[str, object],
    ) -> bool:
        if municipality.ibge_code not in self._items:
            return False
        self._items[municipality.ibge_code] = municipality
        return True

    def delete(self, ibge_code: str) -> bool:
        return self._items.pop(ibge_code, None) is not None


def _search_text(value: str) -> str:
    return "".join(
        character
        for character in normalize("NFKD", value.casefold())
        if not combining(character)
    )

"""PostgreSQL regression tests for reference catalogue idempotency."""

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from municipaldata.database.models.municipality import MunicipalityRecord
from municipaldata.scripts.import_ibge_municipalities import (
    IbgeMunicipality,
    import_municipalities,
)

pytestmark = pytest.mark.integration


def test_reimporting_unchanged_reference_row_preserves_timestamp(
    postgres_session: Session,
) -> None:
    item = IbgeMunicipality(
        ibge_code="4299999",
        name="Synthetic Reference Municipality",
        region="Synthetic Region",
    )

    import_municipalities([item])
    first_timestamp = postgres_session.scalar(
        select(MunicipalityRecord.updated_at).where(
            MunicipalityRecord.ibge_code == item.ibge_code
        )
    )
    import_municipalities([item])
    postgres_session.expire_all()
    second_timestamp = postgres_session.scalar(
        select(MunicipalityRecord.updated_at).where(
            MunicipalityRecord.ibge_code == item.ibge_code
        )
    )

    assert first_timestamp is not None
    assert second_timestamp == first_timestamp

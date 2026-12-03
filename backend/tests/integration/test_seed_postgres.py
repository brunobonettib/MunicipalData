"""PostgreSQL checks for the opt-in, non-destructive demonstration seed."""

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from municipaldata.database.models.financial import AgencyRecord, TransferRecord
from municipaldata.scripts.seed_demo import seed_demo

pytestmark = pytest.mark.integration


def test_repeated_seed_preserves_edits_and_deletions(
    postgres_session: Session,
) -> None:
    existing_demo = postgres_session.scalar(
        select(func.count())
        .select_from(AgencyRecord)
        .where(AgencyRecord.code.like("DEMO-%"))
    )
    if existing_demo:
        pytest.skip("This seed test requires a fresh dedicated test database.")
    first = seed_demo(postgres_session)
    agency = postgres_session.scalar(
        select(AgencyRecord).where(AgencyRecord.code == "DEMO-ADM")
    )
    transfer = postgres_session.scalar(
        select(TransferRecord)
        .where(TransferRecord.transfer_number.like("DEMO-%"))
        .limit(1)
    )
    assert agency is not None
    assert transfer is not None
    agency.name = "Locally edited synthetic agency"
    deleted_id = transfer.id
    postgres_session.execute(
        delete(TransferRecord).where(TransferRecord.id == deleted_id)
    )
    postgres_session.commit()

    second = seed_demo(postgres_session)
    postgres_session.expire_all()

    assert first == {
        "agencies": 5,
        "agreements": 20,
        "amendments": 5,
        "transfers": 40,
    }
    assert second == {
        "agencies": 0,
        "agreements": 0,
        "amendments": 0,
        "transfers": 0,
    }
    assert (
        postgres_session.scalar(
            select(AgencyRecord.name).where(AgencyRecord.code == "DEMO-ADM")
        )
        == "Locally edited synthetic agency"
    )
    assert postgres_session.get(TransferRecord, deleted_id) is None

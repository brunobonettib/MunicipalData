"""Regression tests for exact financial request semantics."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from municipaldata.schemas.financial import AmendmentCreate


@pytest.mark.parametrize(
    ("kind", "amount_delta", "new_end_date"),
    [
        ("VALUE", Decimal("10.00"), None),
        ("TERM", None, date(2027, 1, 1)),
        ("BOTH", Decimal("10.00"), date(2027, 1, 1)),
    ],
)
def test_amendment_accepts_only_the_fields_required_by_kind(
    kind: str,
    amount_delta: Decimal | None,
    new_end_date: date | None,
) -> None:
    amendment = AmendmentCreate(
        agreement_id=uuid4(),
        amendment_number="AD-001",
        kind=kind,  # type: ignore[arg-type]
        amount_delta=amount_delta,
        new_end_date=new_end_date,
        signed_at=date(2026, 12, 1),
        description="Synthetic regression fixture",
    )

    assert amendment.kind == kind


@pytest.mark.parametrize(
    ("kind", "amount_delta", "new_end_date"),
    [
        ("VALUE", None, None),
        ("VALUE", Decimal("10.00"), date(2027, 1, 1)),
        ("TERM", None, None),
        ("TERM", Decimal("10.00"), date(2027, 1, 1)),
        ("BOTH", None, date(2027, 1, 1)),
        ("BOTH", Decimal("10.00"), None),
    ],
)
def test_amendment_rejects_missing_or_irrelevant_fields(
    kind: str,
    amount_delta: Decimal | None,
    new_end_date: date | None,
) -> None:
    with pytest.raises(ValidationError):
        AmendmentCreate(
            agreement_id=uuid4(),
            amendment_number="AD-INVALID",
            kind=kind,  # type: ignore[arg-type]
            amount_delta=amount_delta,
            new_end_date=new_end_date,
            signed_at=date(2026, 12, 1),
            description="Synthetic regression fixture",
        )

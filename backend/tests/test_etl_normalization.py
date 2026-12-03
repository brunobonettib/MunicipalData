"""Tests for locale-aware ETL normalization."""

from datetime import date
from decimal import Decimal

import pytest

from municipaldata.etl.normalization import (
    looks_like_formula,
    normalize_header,
    normalize_status,
    parse_brazilian_money,
    parse_date,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("R$ 1.234.567,89", Decimal("1234567.89")),
        ("850000.00", Decimal("850000.00")),
        ("1.250,5", Decimal("1250.50")),
    ],
)
def test_parse_brazilian_money_preserves_decimal_precision(
    raw: object,
    expected: Decimal,
) -> None:
    assert parse_brazilian_money(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "-1,00",
        "NaN",
        "Infinity",
        "R$ abc",
        "1E3",
        Decimal("1E+3"),
        Decimal("10.999"),
        "10,999",
        "999999999999999.99",
        "9" * 10_000,
        10.5,
    ],
)
def test_parse_brazilian_money_rejects_unsafe_values(raw: object) -> None:
    with pytest.raises(ValueError):
        parse_brazilian_money(raw)


def test_normalizers_handle_portuguese_text_and_dates() -> None:
    assert normalize_header("  Número do Convênio ") == "numero_do_convenio"
    assert normalize_status("Concluído") == "COMPLETED"
    assert parse_date("31/12/2026") == date(2026, 12, 31)
    assert parse_date("2026-12-31") == date(2026, 12, 31)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ('=HYPERLINK("https://example.invalid")', True),
        ("@SUM(A1:A2)", True),
        ("-cmd|' /C calc'!A0", True),
        ("-100,00", False),
        ("Ordinary text", False),
    ],
)
def test_formula_detection_distinguishes_negative_money(
    value: str,
    expected: bool,
) -> None:
    assert looks_like_formula(value) is expected

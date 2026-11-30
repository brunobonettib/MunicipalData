"""Tests for the official IBGE municipality catalogue parser."""

import json

import pytest

from municipaldata.scripts import import_ibge_municipalities


def test_parse_ibge_payload_extracts_required_reference_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        import_ibge_municipalities,
        "EXPECTED_SC_MUNICIPALITY_COUNT",
        2,
    )
    payload = [
        {
            "id": 4200051,
            "nome": "Abdon Batista",
            "regiao-imediata": {"nome": "Joaçaba - Herval d'Oeste"},
        },
        {
            "id": 4200101,
            "nome": "  Abelardo   Luz ",
            "regiao-imediata": {"nome": "Xanxerê"},
        },
    ]

    result = import_ibge_municipalities.parse_ibge_payload(payload)

    assert [municipality.ibge_code for municipality in result] == [
        "4200051",
        "4200101",
    ]
    assert result[1].name == "Abelardo Luz"


def test_parse_ibge_payload_rejects_duplicate_codes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        import_ibge_municipalities,
        "EXPECTED_SC_MUNICIPALITY_COUNT",
        2,
    )
    record = {
        "id": 4200051,
        "nome": "Abdon Batista",
        "regiao-imediata": {"nome": "Joaçaba - Herval d'Oeste"},
    }

    with pytest.raises(ValueError, match="duplicate municipality codes"):
        import_ibge_municipalities.parse_ibge_payload([record, record])


def test_bundled_catalogue_is_complete_and_valid() -> None:
    with import_ibge_municipalities.BUNDLED_CATALOGUE.open(encoding="utf-8") as source:
        municipalities = import_ibge_municipalities.parse_bundled_payload(
            json.load(source)
        )

    assert len(municipalities) == 295
    assert municipalities[0].ibge_code.startswith("42")
    assert all(item.name and item.region for item in municipalities)

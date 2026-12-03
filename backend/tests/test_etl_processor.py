"""Tests for CSV and XLSX extraction and classification."""

from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from openpyxl import Workbook

from municipaldata.etl.processor import AgreementFileProcessor
from municipaldata.etl.readers import TabularReadError
from municipaldata.etl.reporting import build_issue_report_csv

HEADERS = [
    "Identificador Externo",
    "Código IBGE",
    "Município",
    "Órgão",
    "Número Convênio",
    "Objeto",
    "Valor Total",
    "Data Início",
    "Data Fim",
    "Situação",
]

VALID_ROW = [
    "DEMO-001",
    "4205407",
    "Florianópolis",
    "Órgão Demonstrativo",
    "CONV-DEMO-001",
    "[DADO SINTÉTICO] Modernização administrativa",
    "R$ 1.234.567,89",
    "01/02/2026",
    "31/12/2026",
    "Ativo",
]


def _write_csv(path: Path, rows: list[list[object]]) -> None:
    lines = [";".join(str(value) for value in row) for row in [HEADERS, *rows]]
    path.write_text("\n".join(lines), encoding="utf-8-sig")


def test_csv_processor_classifies_valid_invalid_and_duplicate_rows(
    tmp_path: Path,
) -> None:
    path = tmp_path / "agreements.csv"
    missing_code = VALID_ROW.copy()
    missing_code[1] = ""
    negative_amount = VALID_ROW.copy()
    negative_amount[4] = "CONV-DEMO-002"
    negative_amount[6] = "-10,00"
    invalid_range = VALID_ROW.copy()
    invalid_range[4] = "CONV-DEMO-003"
    invalid_range[7] = "31/12/2026"
    invalid_range[8] = "01/01/2026"
    _write_csv(
        path,
        [VALID_ROW, VALID_ROW, missing_code, negative_amount, invalid_range],
    )

    result = AgreementFileProcessor().process(path)

    assert result.total_records == 5
    assert result.valid_count == 1
    assert result.duplicate_count == 1
    assert result.invalid_count == 3
    assert str(result.valid_records[0].total_amount) == "1234567.89"
    assert {issue.code for issue in result.issues} >= {
        "duplicate_business_key",
        "invalid_municipality_ibge_code",
        "invalid_total_amount",
        "invalid_date_range",
    }


def test_xlsx_processor_detects_formula_without_executing_it(tmp_path: Path) -> None:
    path = tmp_path / "agreements.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Convenios"
    worksheet.append(HEADERS)
    formula_row = VALID_ROW.copy()
    formula_row[5] = '=HYPERLINK("https://example.invalid", "click")'
    worksheet.append(formula_row)
    workbook.save(path)
    workbook.close()

    result = AgreementFileProcessor().process(path)

    assert result.valid_count == 0
    assert result.invalid_count == 1
    assert any(issue.code == "dangerous_formula" for issue in result.issues)


def test_processor_rejects_missing_columns(tmp_path: Path) -> None:
    path = tmp_path / "incomplete.csv"
    path.write_text("Código IBGE;Município\n4205407;Florianópolis", encoding="utf-8")

    with pytest.raises(ValueError, match="Missing required columns"):
        AgreementFileProcessor().process(path)


def test_reader_rejects_unsupported_extension(tmp_path: Path) -> None:
    path = tmp_path / "agreements.xlsm"
    path.write_bytes(b"not a workbook")

    with pytest.raises(TabularReadError, match="Only CSV and XLSX"):
        AgreementFileProcessor().process(path)


def test_processor_reports_persistence_length_violation_by_row(tmp_path: Path) -> None:
    path = tmp_path / "long-agency.csv"
    row = VALID_ROW.copy()
    row[3] = "A" * 201
    _write_csv(path, [row])

    result = AgreementFileProcessor().process(path)

    assert result.valid_count == 0
    assert result.invalid_count == 1
    issue = next(issue for issue in result.issues if issue.field == "agency")
    assert issue.code == "invalid_agency"
    assert "200 character limit" in issue.message


def test_xlsx_reader_rejects_controlled_compression_amplification() -> None:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("xl/sharedStrings.xml", b"0" * (1024 * 1024))

    with pytest.raises(TabularReadError, match="unsafe compression ratio"):
        AgreementFileProcessor().process_content(buffer.getvalue(), "unsafe.xlsx")


def test_committed_csv_and_xlsx_samples_have_matching_classification() -> None:
    project_root = Path(__file__).resolve().parents[2]
    processor = AgreementFileProcessor()

    csv_result = processor.process(project_root / "data/samples/agreements_demo.csv")
    xlsx_result = processor.process(project_root / "data/samples/agreements_demo.xlsx")

    assert (
        csv_result.total_records,
        csv_result.valid_count,
        csv_result.invalid_count,
        csv_result.duplicate_count,
    ) == (13, 3, 9, 1)
    assert (
        xlsx_result.total_records,
        xlsx_result.valid_count,
        xlsx_result.invalid_count,
        xlsx_result.duplicate_count,
    ) == (13, 3, 9, 1)


def test_issue_report_is_utf8_and_contains_traceable_codes(tmp_path: Path) -> None:
    path = tmp_path / "invalid.csv"
    invalid_row = VALID_ROW.copy()
    invalid_row[1] = "invalid"
    _write_csv(path, [invalid_row])

    result = AgreementFileProcessor().process(path)
    report = build_issue_report_csv(result)

    assert report.startswith(b"\xef\xbb\xbf")
    decoded = report.decode("utf-8-sig")
    assert "row_number;field;code;message" in decoded
    assert "2;municipality_ibge_code;invalid_municipality_ibge_code" in decoded

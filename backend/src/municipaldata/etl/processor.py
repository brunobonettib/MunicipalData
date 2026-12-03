"""Agreement file normalization, validation, and deduplication."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from pandas import DataFrame, Series

from municipaldata.core.domain_limits import (
    AGENCY_NAME_MAX_LENGTH,
    AGREEMENT_NUMBER_MAX_LENGTH,
    DESCRIPTION_MAX_LENGTH,
    EXTERNAL_ID_MAX_LENGTH,
    MUNICIPALITY_NAME_MAX_LENGTH,
)
from municipaldata.etl.contracts import (
    DuplicateRecord,
    NormalizedAgreement,
    ProcessingIssue,
    ProcessingResult,
)
from municipaldata.etl.normalization import (
    REQUIRED_COLUMNS,
    canonical_column,
    looks_like_formula,
    normalize_ibge_code,
    normalize_optional_text,
    normalize_status,
    normalize_text,
    parse_brazilian_money,
    parse_date,
)
from municipaldata.etl.readers import read_tabular_content, read_tabular_file


class AgreementFileProcessor:
    """Transform CSV/XLSX agreement rows into safe, typed records."""

    def __init__(self, *, max_rows: int = 10_000) -> None:
        self._max_rows = max_rows

    def process(self, path: Path) -> ProcessingResult:
        tabular_data = read_tabular_file(path, max_rows=self._max_rows)
        return self._process_tabular_data(tabular_data.frame, tabular_data.source_file)

    def process_content(self, content: bytes, file_name: str) -> ProcessingResult:
        """Process upload bytes without persisting the untrusted raw file."""
        tabular_data = read_tabular_content(
            content,
            file_name,
            max_rows=self._max_rows,
        )
        return self._process_tabular_data(tabular_data.frame, tabular_data.source_file)

    def _process_tabular_data(
        self,
        source_frame: DataFrame,
        source_file: Path,
    ) -> ProcessingResult:
        frame = self._normalize_layout(source_frame)
        valid_records: list[NormalizedAgreement] = []
        issues: list[ProcessingIssue] = []
        duplicates: list[DuplicateRecord] = []
        first_rows_by_key: dict[tuple[str, str, str], int] = {}

        for index, row in frame.iterrows():
            source_row = int(index) + 2
            row_issues: list[ProcessingIssue] = []
            self._detect_dangerous_values(row, source_row, row_issues)
            record = self._normalize_row(row, source_row, row_issues)
            issues.extend(row_issues)
            if record is None or row_issues:
                continue

            original_row = first_rows_by_key.get(record.business_key)
            if original_row is not None:
                duplicates.append(
                    DuplicateRecord(
                        row_number=source_row,
                        original_row_number=original_row,
                        business_key=record.business_key,
                    )
                )
                issues.append(
                    ProcessingIssue(
                        row_number=source_row,
                        field=None,
                        code="duplicate_business_key",
                        message=f"Record duplicates source row {original_row}.",
                    )
                )
                continue

            first_rows_by_key[record.business_key] = source_row
            valid_records.append(record)

        return ProcessingResult(
            source_file=source_file,
            total_records=len(frame.index),
            valid_records=tuple(valid_records),
            issues=tuple(issues),
            duplicates=tuple(duplicates),
        )

    @staticmethod
    def _normalize_layout(frame: DataFrame) -> DataFrame:
        canonical_columns = [canonical_column(column) for column in frame.columns]
        duplicates = {
            column
            for column in canonical_columns
            if canonical_columns.count(column) > 1
        }
        if duplicates:
            joined = ", ".join(sorted(duplicates))
            raise ValueError(f"Multiple source columns map to: {joined}.")

        normalized = frame.copy()
        normalized.columns = canonical_columns
        missing = REQUIRED_COLUMNS - set(canonical_columns)
        if missing:
            joined = ", ".join(sorted(missing))
            raise ValueError(f"Missing required columns: {joined}.")
        if "external_id" not in normalized.columns:
            normalized["external_id"] = ""
        return normalized

    @staticmethod
    def _detect_dangerous_values(
        row: Series,
        source_row: int,
        issues: list[ProcessingIssue],
    ) -> None:
        for field, value in row.items():
            if looks_like_formula(value):
                issues.append(
                    ProcessingIssue(
                        row_number=source_row,
                        field=str(field),
                        code="dangerous_formula",
                        message="Formula-like content is not accepted.",
                    )
                )

    def _normalize_row(
        self,
        row: Series,
        source_row: int,
        issues: list[ProcessingIssue],
    ) -> NormalizedAgreement | None:
        values: dict[str, Any] = {}
        rules: dict[str, Callable[[object], object]] = {
            "external_id": lambda value: normalize_optional_text(
                value, field="external_id", max_length=EXTERNAL_ID_MAX_LENGTH
            ),
            "municipality_ibge_code": normalize_ibge_code,
            "municipality_name": lambda value: normalize_text(
                value,
                field="municipality_name",
                max_length=MUNICIPALITY_NAME_MAX_LENGTH,
            ),
            "agency": lambda value: normalize_text(
                value, field="agency", max_length=AGENCY_NAME_MAX_LENGTH
            ),
            "agreement_number": lambda value: normalize_text(
                value,
                field="agreement_number",
                max_length=AGREEMENT_NUMBER_MAX_LENGTH,
            ),
            "description": lambda value: normalize_text(
                value, field="description", max_length=DESCRIPTION_MAX_LENGTH
            ),
            "total_amount": parse_brazilian_money,
            "start_date": parse_date,
            "end_date": parse_date,
            "status": normalize_status,
        }
        for field, rule in rules.items():
            try:
                values[field] = rule(row[field])
            except ValueError as error:
                issues.append(
                    ProcessingIssue(
                        row_number=source_row,
                        field=field,
                        code=f"invalid_{field}",
                        message=str(error),
                    )
                )

        if issues:
            return None
        if values["end_date"] < values["start_date"]:
            issues.append(
                ProcessingIssue(
                    row_number=source_row,
                    field="end_date",
                    code="invalid_date_range",
                    message="End date cannot be earlier than start date.",
                )
            )
            return None
        return NormalizedAgreement(source_row=source_row, **values)

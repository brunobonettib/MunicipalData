"""Framework-independent ETL result contracts."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path


@dataclass(frozen=True, slots=True)
class NormalizedAgreement:
    """One normalized agreement record ready for later persistence."""

    external_id: str | None
    municipality_ibge_code: str
    municipality_name: str
    agency: str
    agreement_number: str
    description: str
    total_amount: Decimal
    start_date: date
    end_date: date
    status: str
    source_row: int

    @property
    def business_key(self) -> tuple[str, str, str]:
        return (
            self.agreement_number.casefold(),
            self.municipality_ibge_code,
            self.agency.casefold(),
        )


@dataclass(frozen=True, slots=True)
class ProcessingIssue:
    """A traceable row or layout validation problem."""

    row_number: int | None
    field: str | None
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class DuplicateRecord:
    """A record rejected because its business key already appeared."""

    row_number: int
    original_row_number: int
    business_key: tuple[str, str, str]


@dataclass(frozen=True, slots=True)
class ProcessingResult:
    """Complete deterministic outcome of one tabular file."""

    source_file: Path
    total_records: int
    valid_records: tuple[NormalizedAgreement, ...]
    issues: tuple[ProcessingIssue, ...]
    duplicates: tuple[DuplicateRecord, ...]

    @property
    def valid_count(self) -> int:
        return len(self.valid_records)

    @property
    def duplicate_count(self) -> int:
        return len(self.duplicates)

    @property
    def invalid_count(self) -> int:
        invalid_rows = {
            issue.row_number
            for issue in self.issues
            if issue.row_number is not None and issue.code != "duplicate_business_key"
        }
        return len(invalid_rows)

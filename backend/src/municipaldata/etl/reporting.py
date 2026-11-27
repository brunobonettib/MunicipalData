"""Safe, portable processing reports."""

import csv
from collections.abc import Iterable
from io import StringIO

from municipaldata.etl.contracts import ProcessingIssue, ProcessingResult
from municipaldata.etl.normalization import looks_like_formula

REPORT_HEADERS = ("row_number", "field", "code", "message")


def build_issue_report_csv(result: ProcessingResult) -> bytes:
    """Return a UTF-8 CSV report protected against spreadsheet formula injection."""
    return build_issues_csv(result.issues)


def build_issues_csv(issues: Iterable[ProcessingIssue]) -> bytes:
    """Serialize any persisted or in-memory issue collection safely."""
    output = StringIO(newline="")
    writer = csv.writer(output, delimiter=";")
    writer.writerow(REPORT_HEADERS)
    for issue in issues:
        writer.writerow(
            (
                issue.row_number or "",
                _safe_cell(issue.field or ""),
                _safe_cell(issue.code),
                _safe_cell(issue.message),
            )
        )
    return output.getvalue().encode("utf-8-sig")


def _safe_cell(value: str) -> str:
    return f"'{value}" if looks_like_formula(value) else value

"""Safe CSV and XLSX extraction without formula execution."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from pandas import DataFrame


class TabularReadError(ValueError):
    """Raised when an input file cannot be safely extracted."""


@dataclass(frozen=True, slots=True)
class TabularData:
    frame: DataFrame
    source_file: Path


def read_tabular_file(path: Path, *, max_rows: int = 10_000) -> TabularData:
    """Extract one supported file with every identifier initially preserved."""
    return read_tabular_content(path.read_bytes(), path.name, max_rows=max_rows)


def read_tabular_content(
    content: bytes,
    file_name: str,
    *,
    max_rows: int = 10_000,
) -> TabularData:
    """Extract supported in-memory content after upload size validation."""
    source_file = Path(file_name)
    suffix = source_file.suffix.casefold()
    try:
        if suffix == ".csv":
            if b"\x00" in content:
                raise TabularReadError("CSV content cannot contain null bytes.")
            frame = pd.read_csv(
                BytesIO(content),
                dtype=object,
                keep_default_na=False,
                sep=None,
                engine="python",
                nrows=max_rows + 1,
                encoding="utf-8-sig",
            )
        elif suffix == ".xlsx":
            if not content.startswith(b"PK"):
                raise TabularReadError("XLSX content is not a valid ZIP package.")
            frame = _read_xlsx(content, max_rows=max_rows)
        else:
            raise TabularReadError("Only CSV and XLSX files are supported.")
    except TabularReadError:
        raise
    except Exception as error:
        raise TabularReadError(
            "The tabular file is malformed or unreadable."
        ) from error

    if len(frame.index) > max_rows:
        raise TabularReadError(f"The file exceeds the {max_rows} row limit.")
    if frame.columns.empty:
        raise TabularReadError("The file does not contain a header row.")
    return TabularData(frame=frame, source_file=source_file)


def _read_xlsx(content: bytes, *, max_rows: int) -> DataFrame:
    workbook = load_workbook(
        BytesIO(content),
        read_only=True,
        data_only=False,
        keep_links=False,
    )
    try:
        worksheet = workbook.active
        rows = worksheet.iter_rows(values_only=True)
        header = next(rows, None)
        if header is None:
            raise TabularReadError("The workbook is empty.")
        values = []
        for row_number, row in enumerate(rows, start=1):
            if row_number > max_rows:
                raise TabularReadError(f"The file exceeds the {max_rows} row limit.")
            values.append(row)
        return pd.DataFrame(values, columns=header, dtype=object)
    finally:
        workbook.close()

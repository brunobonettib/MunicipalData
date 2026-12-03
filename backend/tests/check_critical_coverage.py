"""Fail CI when security-, finance-, or ETL-critical coverage regresses."""

import json
from pathlib import Path

THRESHOLDS = {
    "services/financial.py": 65.0,
    "services/file_import.py": 90.0,
    "services/security.py": 85.0,
    "etl/normalization.py": 90.0,
    "etl/readers.py": 80.0,
    "api/routes/financial.py": 80.0,
    "api/routes/security.py": 80.0,
}


def main() -> None:
    report = json.loads(Path("coverage.json").read_text(encoding="utf-8"))
    files = {
        name.replace("\\", "/"): details for name, details in report["files"].items()
    }
    failures: list[str] = []
    for suffix, minimum in THRESHOLDS.items():
        matching = [details for name, details in files.items() if name.endswith(suffix)]
        if len(matching) != 1:
            failures.append(
                f"{suffix}: expected one coverage entry, found {len(matching)}"
            )
            continue
        actual = float(matching[0]["summary"]["percent_covered"])
        if actual < minimum:
            failures.append(f"{suffix}: {actual:.1f}% is below {minimum:.1f}%")
    if failures:
        raise SystemExit("Critical coverage regression:\n" + "\n".join(failures))
    print("Critical module coverage thresholds passed.")


if __name__ == "__main__":
    main()

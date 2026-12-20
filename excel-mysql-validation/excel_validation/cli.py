"""Command-line interface.

Examples:
    python -m excel_validation.cli samples/tickets_sample.csv
    python -m excel_validation.cli samples/tickets_sample.xlsx --upload
    DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/tickets \
        python -m excel_validation.cli samples/tickets_sample.csv --upload
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .validator import init_db, make_engine, process_sheet


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate an Excel/CSV sheet against the database, "
                    "then optionally upload only the valid rows."
    )
    parser.add_argument("sheet", help="Path to a .csv or .xlsx file")
    parser.add_argument("--database-url", default=os.getenv("DATABASE_URL", "sqlite:///./tickets.db"))
    parser.add_argument("--upload", action="store_true",
                        help="Upload validated rows (default: validate/report only)")
    parser.add_argument("--report", help="Also write the JSON report to this path")
    args = parser.parse_args(argv)

    sheet = Path(args.sheet)
    if not sheet.is_file():
        print(f"File not found: {sheet}", file=sys.stderr)
        return 2

    engine = make_engine(args.database_url)
    init_db(engine, seed=True)
    report = process_sheet(sheet, sheet.name, engine, upload=args.upload)

    print(json.dumps(report, indent=2))
    print(
        f"\nSummary: {report['valid_count']} valid, {report['invalid_count']} invalid, "
        f"{report['uploaded_count']} uploaded.",
        file=sys.stderr,
    )
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

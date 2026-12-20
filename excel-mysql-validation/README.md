# Excel-to-MySQL Data Validation Automation

A small Python automation demo for a common data-operations workflow:

1. A ticket arrives asking for data from an Excel sheet to be added to MySQL.
2. The sheet is **checked first** — required fields, data types/formats,
   duplicates inside the sheet, and rows already present in the database.
3. **Only validated rows are uploaded**; invalid rows come back in a report
   with row numbers and reasons.

> Original portfolio demo with fictional sample data. No company data.
> SQLite is the zero-setup demo database; point `DATABASE_URL` at MySQL
> for the real thing.

![Validation report (sample data)](docs/images/validation-report.png)

## What it checks

- Required columns and required fields per row
- Email format, priority values, numeric/non-negative amounts,
  `YYYY-MM-DD` dates
- Duplicate `ticket_id` values inside the sheet
- `ticket_id` values already present in the database

The sample sheet has 8 rows: 2 valid, 6 invalid (one of each failure type),
so the report is easy to walk through in a demo.

## Quick start (CLI)

```bash
pip install -r ../requirements.txt

# Validate only (report, no upload)
python -m excel_validation.cli samples/tickets_sample.csv

# Validate and upload only the valid rows
python -m excel_validation.cli samples/tickets_sample.xlsx --upload

# Against MySQL
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/tickets \
  python -m excel_validation.cli samples/tickets_sample.csv --upload
```

The demo database is seeded with two existing tickets (`TKT-1001`,
`TKT-1002`) so the "already exists in database" check fires on the sample.

## FastAPI endpoints

```bash
uvicorn excel_validation.api:app --port 8001

curl -X POST "http://localhost:8001/validate?upload=false" \
  -F "file=@samples/tickets_sample.csv"
curl http://localhost:8001/tickets
```

## Structure

```
excel_validation/
  validator.py   Pandas/openpyxl reading, validation rules, DB upload
  cli.py         Command-line interface
  api.py         FastAPI app (/validate, /tickets, /health)
samples/         tickets_sample.csv / .xlsx (fictional data)
tests/           pytest tests
docs/images/     Validation-report image (sample data)
```

## Tests

```bash
python -m pytest -q tests
```

## What this demonstrates

Pandas/openpyxl spreadsheet handling, SQLAlchemy database access
(SQLite/MySQL), defensive data validation before writes, clear
row-level error reporting, and CLI + REST interfaces over one core module.

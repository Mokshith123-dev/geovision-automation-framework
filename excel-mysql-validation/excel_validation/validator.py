"""Validate spreadsheet rows against a database before uploading them.

Workflow this automates (a common data-operations ticket):
1. A ticket arrives asking for data from an Excel sheet to be added to MySQL.
2. The sheet is checked first: required fields, data types/formats,
   duplicates inside the sheet, and rows already present in the database.
3. Only validated rows are uploaded; invalid rows are reported with reasons.

SQLite is the demo default. For MySQL set e.g.
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/tickets
"""

from __future__ import annotations

import io
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import Column, Float, MetaData, String, Table, create_engine, select

REQUIRED_FIELDS = ["ticket_id", "customer_email", "issue_type", "priority", "created_date"]
VALID_PRIORITIES = {"low", "medium", "high", "critical"}
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

metadata = MetaData()
tickets_table = Table(
    "tickets",
    metadata,
    Column("ticket_id", String(64), primary_key=True),
    Column("customer_email", String(255), nullable=False),
    Column("issue_type", String(128), nullable=False),
    Column("priority", String(16), nullable=False),
    Column("amount", Float, nullable=True),
    Column("created_date", String(32), nullable=False),
)

# Sample seed rows already present in the database (fictional data).
SEED_ROWS = [
    {"ticket_id": "TKT-1001", "customer_email": "anita@example.com",
     "issue_type": "login", "priority": "high", "amount": 0.0, "created_date": "2026-12-01"},
    {"ticket_id": "TKT-1002", "customer_email": "ravi@example.com",
     "issue_type": "billing", "priority": "medium", "amount": 1499.0, "created_date": "2026-12-02"},
]


def make_engine(database_url: str = "sqlite:///./tickets.db"):
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)


def init_db(engine, seed: bool = True) -> None:
    metadata.create_all(engine)
    if seed:
        with engine.begin() as conn:
            existing = set(conn.scalars(select(tickets_table.c.ticket_id)).all())
            for row in SEED_ROWS:
                if row["ticket_id"] not in existing:
                    conn.execute(tickets_table.insert().values(**row))


def read_sheet(source: str | Path | bytes, filename: str = "") -> pd.DataFrame:
    """Read a .csv or .xlsx sheet into a DataFrame of strings."""
    name = filename or (str(source) if isinstance(source, (str, Path)) else "")
    if isinstance(source, bytes):
        buffer: io.BytesIO | str | Path = io.BytesIO(source)
    else:
        buffer = source
    if name.lower().endswith((".xlsx", ".xls")):
        frame = pd.read_excel(buffer, dtype=str, engine="openpyxl")
    else:
        frame = pd.read_csv(buffer, dtype=str, keep_default_na=False)
    frame.columns = [str(c).strip() for c in frame.columns]
    return frame.fillna("")


def _validate_row(row: dict, seen_ids: set[str], existing_ids: set[str]) -> list[str]:
    reasons: list[str] = []
    for field in REQUIRED_FIELDS:
        if not str(row.get(field, "")).strip():
            reasons.append(f"missing required field: {field}")

    ticket_id = str(row.get("ticket_id", "")).strip()
    if ticket_id:
        if ticket_id in seen_ids:
            reasons.append(f"duplicate ticket_id in sheet: {ticket_id}")
        if ticket_id in existing_ids:
            reasons.append(f"ticket_id already exists in database: {ticket_id}")

    email = str(row.get("customer_email", "")).strip()
    if email and not _EMAIL_RE.match(email):
        reasons.append(f"invalid email format: {email}")

    priority = str(row.get("priority", "")).strip().lower()
    if priority and priority not in VALID_PRIORITIES:
        reasons.append(f"invalid priority: {priority} (expected {sorted(VALID_PRIORITIES)})")

    amount = str(row.get("amount", "")).strip()
    if amount:
        try:
            if float(amount) < 0:
                reasons.append(f"amount must not be negative: {amount}")
        except ValueError:
            reasons.append(f"amount is not a number: {amount}")

    created = str(row.get("created_date", "")).strip()
    if created:
        try:
            datetime.strptime(created, "%Y-%m-%d")
        except ValueError:
            reasons.append(f"created_date must be YYYY-MM-DD: {created}")

    return reasons


def validate_frame(frame: pd.DataFrame, engine) -> dict:
    """Validate every row; return a report with valid/invalid rows and reasons."""
    missing_columns = [f for f in REQUIRED_FIELDS if f not in frame.columns]
    if missing_columns:
        return {
            "total_rows": int(len(frame)),
            "valid_rows": [],
            "invalid_rows": [{
                "row_number": None,
                "ticket_id": None,
                "reasons": [f"sheet is missing required column(s): {', '.join(missing_columns)}"],
            }],
        }

    with engine.connect() as conn:
        existing_ids = set(conn.scalars(select(tickets_table.c.ticket_id)).all())

    valid_rows: list[dict] = []
    invalid_rows: list[dict] = []
    seen_ids: set[str] = set()

    for index, raw in enumerate(frame.to_dict(orient="records")):
        row = {str(k): ("" if v is None else str(v).strip()) for k, v in raw.items()}
        reasons = _validate_row(row, seen_ids, existing_ids)
        ticket_id = row.get("ticket_id", "")
        if ticket_id:
            seen_ids.add(ticket_id)
        if reasons:
            invalid_rows.append({
                "row_number": index + 2,  # +1 header, +1 for 1-based rows
                "ticket_id": ticket_id or None,
                "reasons": reasons,
            })
        else:
            valid_rows.append({
                "ticket_id": ticket_id,
                "customer_email": row["customer_email"],
                "issue_type": row["issue_type"],
                "priority": row["priority"].lower(),
                "amount": float(row["amount"]) if row.get("amount") else None,
                "created_date": row["created_date"],
            })

    return {
        "total_rows": int(len(frame)),
        "valid_count": len(valid_rows),
        "invalid_count": len(invalid_rows),
        "valid_rows": valid_rows,
        "invalid_rows": invalid_rows,
    }


def upload_valid_rows(report: dict, engine) -> int:
    """Insert only the validated rows. Returns how many were uploaded."""
    rows = report.get("valid_rows", [])
    if not rows:
        return 0
    with engine.begin() as conn:
        conn.execute(tickets_table.insert(), rows)
    return len(rows)


def process_sheet(source, filename: str, engine, upload: bool = False) -> dict:
    """Full pipeline: read sheet -> validate against DB -> optionally upload."""
    frame = read_sheet(source, filename)
    report = validate_frame(frame, engine)
    report["uploaded_count"] = upload_valid_rows(report, engine) if upload else 0
    return report

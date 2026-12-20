"""Small FastAPI app exposing the validation pipeline over REST.

Run:  uvicorn excel_validation.api:app --port 8001
"""

from __future__ import annotations

import os

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from sqlalchemy import select

from .validator import init_db, make_engine, process_sheet, tickets_table

app = FastAPI(
    title="Excel-to-MySQL Data Validation Automation",
    version="1.0.0",
    description="Validate Excel/CSV rows against the database; upload only valid rows.",
)

_engine = make_engine(os.getenv("DATABASE_URL", "sqlite:///./tickets.db"))
init_db(_engine, seed=True)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": "Excel-to-MySQL Data Validation Automation"}


@app.post("/validate")
async def validate(file: UploadFile = File(...),
                   upload: bool = Query(default=False)) -> dict:
    filename = file.filename or "sheet.csv"
    if not filename.lower().endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(status_code=415, detail="Upload a .csv or .xlsx file.")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    return process_sheet(data, filename, _engine, upload=upload)


@app.get("/tickets")
def list_tickets() -> dict:
    with _engine.connect() as conn:
        rows = conn.execute(select(tickets_table)).mappings().all()
    return {"count": len(rows), "tickets": [dict(r) for r in rows]}

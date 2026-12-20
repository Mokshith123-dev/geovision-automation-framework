"""Flask variant of the validation API (same core module).

Run:  flask --app excel_validation.flask_app run --port 8004
Demonstrates the Flask stack alongside the FastAPI version in api.py.
"""

from __future__ import annotations

import os

from flask import Flask, jsonify, request

from .validator import init_db, make_engine, process_sheet

app = Flask(__name__)
_engine = make_engine(os.getenv("DATABASE_URL", "sqlite:///./tickets.db"))
init_db(_engine, seed=True)


@app.get("/health")
def health():
    return jsonify(status="ok", app="Excel-to-MySQL Validation (Flask)")


@app.post("/validate")
def validate():
    upload = request.files.get("file")
    if upload is None or not upload.filename:
        return jsonify(error="multipart file field 'file' is required"), 422
    if not upload.filename.lower().endswith((".csv", ".xlsx", ".xls")):
        return jsonify(error="Upload a .csv or .xlsx file."), 415
    data = upload.read()
    if not data:
        return jsonify(error="Uploaded file is empty."), 400
    report = process_sheet(
        data, upload.filename, _engine,
        upload=request.args.get("upload") == "true",
    )
    return jsonify(report)

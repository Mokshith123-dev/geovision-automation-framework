from pathlib import Path

import pytest
from sqlalchemy import select

from excel_validation.validator import (
    init_db,
    make_engine,
    process_sheet,
    read_sheet,
    tickets_table,
    upload_valid_rows,
    validate_frame,
)

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture()
def engine(tmp_path):
    eng = make_engine(f"sqlite:///{tmp_path}/tickets.db")
    init_db(eng, seed=True)
    return eng


def test_sample_csv_validation(engine):
    report = process_sheet(SAMPLES / "tickets_sample.csv", "tickets_sample.csv", engine)
    assert report["total_rows"] == 8
    assert report["valid_count"] == 2
    assert report["invalid_count"] == 6
    assert report["uploaded_count"] == 0

    reasons = " ".join(
        reason for row in report["invalid_rows"] for reason in row["reasons"]
    )
    assert "already exists in database" in reasons      # TKT-1001 seeded
    assert "invalid email" in reasons                    # TKT-2003
    assert "invalid priority" in reasons                 # TKT-2004
    assert "duplicate ticket_id in sheet" in reasons     # second TKT-2002
    assert "missing required field" in reasons           # TKT-2005
    assert "must not be negative" in reasons             # TKT-2006
    assert "YYYY-MM-DD" in reasons                       # TKT-2006 date


def test_upload_inserts_only_valid_rows(engine):
    report = process_sheet(
        SAMPLES / "tickets_sample.csv", "tickets_sample.csv", engine, upload=True
    )
    assert report["uploaded_count"] == 2
    with engine.connect() as conn:
        ids = set(conn.scalars(select(tickets_table.c.ticket_id)).all())
    assert ids == {"TKT-1001", "TKT-1002", "TKT-2001", "TKT-2002"}


def test_second_upload_finds_rows_already_present(engine):
    process_sheet(SAMPLES / "tickets_sample.csv", "tickets_sample.csv", engine, upload=True)
    report = process_sheet(SAMPLES / "tickets_sample.csv", "tickets_sample.csv", engine)
    assert report["valid_count"] == 0


def test_sample_xlsx_reads_and_validates(engine):
    frame = read_sheet(SAMPLES / "tickets_sample.xlsx", "tickets_sample.xlsx")
    report = validate_frame(frame, engine)
    assert report["total_rows"] == 8
    assert report["valid_count"] == 2


def test_missing_column_is_reported(engine):
    frame = read_sheet(b"ticket_id,priority\nTKT-1,high\n", "bad.csv")
    report = validate_frame(frame, engine)
    assert report["valid_rows"] == []
    assert "missing required column" in report["invalid_rows"][0]["reasons"][0]


def test_upload_with_no_valid_rows_inserts_nothing(engine):
    assert upload_valid_rows({"valid_rows": []}, engine) == 0

from pathlib import Path

from fastapi.testclient import TestClient

from excel_validation.api import app

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_validate_endpoint_reports_without_uploading():
    with (SAMPLES / "tickets_sample.csv").open("rb") as handle:
        response = client.post(
            "/validate",
            files={"file": ("tickets_sample.csv", handle, "text/csv")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["total_rows"] == 8
    assert body["uploaded_count"] == 0
    assert body["valid_count"] + body["invalid_count"] == 8


def test_validate_rejects_wrong_file_type():
    response = client.post(
        "/validate", files={"file": ("notes.txt", b"hello", "text/plain")}
    )
    assert response.status_code == 415

import io
from pathlib import Path

from excel_validation.flask_app import app

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
client = app.test_client()


def test_flask_health_and_validate():
    assert client.get("/health").json["status"] == "ok"
    data = (SAMPLES / "tickets_sample.csv").read_bytes()
    response = client.post(
        "/validate",
        data={"file": (io.BytesIO(data), "tickets_sample.csv")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert response.json["total_rows"] == 8

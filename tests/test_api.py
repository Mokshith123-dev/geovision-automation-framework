import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.runner import make_sample_tile

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture()
def client(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path}/test.db")
    with TestClient(app) as test_client:
        yield test_client


def test_health_and_sample_endpoints(client):
    assert client.get("/health").json()["status"] == "ok"
    config = client.get("/sample/map-config").json()
    assert config["zoom"] == 12
    datasets = client.get("/sample/datasets").json()["datasets"]
    assert "hyderabad_landmarks.geojson" in datasets


def test_validate_geojson_endpoint(client):
    payload = json.loads((SAMPLES / "hyderabad_landmarks.geojson").read_text())
    response = client.post("/validate/geojson", json=payload)
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_validate_kml_endpoint(client):
    with (SAMPLES / "hyderabad_landmarks.kml").open("rb") as handle:
        response = client.post(
            "/validate/kml",
            files={"file": ("landmarks.kml", handle, "application/vnd.google-earth.kml+xml")},
        )
    assert response.status_code == 200
    assert response.json()["valid"] is True


def test_compare_images_endpoint(client):
    tile = make_sample_tile()
    response = client.post(
        "/compare-images",
        files={
            "baseline": ("baseline.png", tile, "image/png"),
            "candidate": ("candidate.png", tile, "image/png"),
        },
    )
    assert response.status_code == 200
    assert response.json()["similarity_percent"] == 100.0


def test_run_lifecycle_and_stats(client):
    created = client.post("/runs", json={"name": "CI sample suite"})
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "passed"
    assert body["failed"] == 0
    assert body["total"] == body["passed"] > 0
    assert any(r["name"].startswith("geojson:") for r in body["results"])
    assert any(r["name"].startswith("image_compare:") for r in body["results"])

    listing = client.get("/runs").json()
    assert len(listing) == 1

    detail = client.get(f"/runs/{body['id']}")
    assert detail.status_code == 200
    assert detail.json()["name"] == "CI sample suite"

    stats = client.get("/stats").json()
    assert stats["total_runs"] == 1
    assert stats["pass_rate_percent"] == 100.0


def test_unknown_run_is_404(client):
    assert client.get("/runs/does-not-exist").status_code == 404

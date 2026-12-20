"""Tests for richer GeoVision features: geo math, dashboard, reports, seed/stats."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.geo_math import (
    coordinate_precision,
    find_duplicates,
    haversine_km,
    pairwise_distances,
    route_length_km,
)
from app.services.geojson_validator import validate_geojson
from app.services.runner import run_sample_suite

SAMPLES = Path(__file__).resolve().parent.parent / "samples"
CHARMINAR = [78.4747, 17.3616]
HUSSAIN_SAGAR = [78.4738, 17.4239]


@pytest.fixture()
def client(tmp_path):
    app = create_app(database_url=f"sqlite:///{tmp_path}/test.db")
    with TestClient(app) as test_client:
        yield test_client


def test_haversine_known_distance():
    # Charminar -> Hussain Sagar, Hyderabad: about 6.9 km.
    assert haversine_km(CHARMINAR, HUSSAIN_SAGAR) == pytest.approx(6.93, abs=0.15)
    assert haversine_km(CHARMINAR, CHARMINAR) == 0.0


def test_route_length_and_pairwise():
    route = [[78.465, 17.425], [78.4738, 17.4239], [78.482, 17.42]]
    assert route_length_km(route) == pytest.approx(1.86, abs=0.2)
    pairs = pairwise_distances([
        {"name": "A", "coordinates": CHARMINAR},
        {"name": "B", "coordinates": HUSSAIN_SAGAR},
        {"name": "C", "coordinates": [78.4011, 17.3833]},
    ])
    assert len(pairs) == 3
    assert pairs[0]["distance_km"] <= pairs[-1]["distance_km"]


def test_duplicates_and_precision():
    dup = find_duplicates(["A", "a", "B"], [[1.0, 2.0], [1.0, 2.0], [3.0, 4.0]])
    assert dup["duplicate_names"] == ["a"]
    assert dup["duplicate_coordinates"] == [[1.0, 2.0]]
    precision = coordinate_precision([[78.4747, 17.36], [78.48, 17.4]])
    assert precision["min_decimal_places"] == 1
    assert precision["max_decimal_places"] == 4


def test_validator_new_checks_and_analytics():
    payload = json.loads((SAMPLES / "hyderabad_landmarks.geojson").read_text())
    report = validate_geojson(payload)
    names = {c["name"] for c in report["checks"]}
    assert {"layer_completeness", "no_duplicate_placemarks", "coordinate_precision",
            "placemark_distances_computed", "route_length_computed"} <= names
    assert report["valid"] is True
    assert report["summary"]["routes"][0]["name"] == "Necklace Road"
    assert report["summary"]["routes"][0]["length_km"] > 0
    assert len(report["summary"]["distances_km"]) == 3


def test_sample_suite_grew_and_passes():
    results = run_sample_suite()
    assert len(results) == 27
    assert all(r["passed"] for r in results)


def test_dashboard_is_rich(client):
    client.post("/demo/seed", params={"count": 2})
    page = client.get("/")
    assert page.status_code == 200
    for text in ("GeoVision", "Charminar", "Golconda Fort", "Placemark distances",
                 "Validation results", "Run trend", "report.html"):
        assert text in page.text


def test_landmarks_and_distance_endpoints(client):
    data = client.get("/sample/landmarks").json()
    assert len(data["placemarks"]) == 3
    assert data["routes"][0]["length_km"] > 0
    resp = client.post("/distance", json={
        "from_coordinates": CHARMINAR, "to_coordinates": HUSSAIN_SAGAR})
    assert resp.status_code == 200
    assert resp.json()["distance_km"] == pytest.approx(6.93, abs=0.15)
    bad = client.post("/distance", json={
        "from_coordinates": [200.0, 17.0], "to_coordinates": HUSSAIN_SAGAR})
    assert bad.status_code == 422


def test_seed_stats_trend_and_reports(client):
    seeded = client.post("/demo/seed", params={"count": 3})
    assert seeded.status_code == 201
    assert seeded.json()["seeded_runs"] == 3
    stats = client.get("/stats").json()
    assert stats["total_runs"] == 3
    assert len(stats["trend"]) == 3
    assert stats["average_checks_per_run"] == 27
    assert stats["last_run_at"] is not None

    run_id = seeded.json()["run_ids"][0]
    html_report = client.get(f"/runs/{run_id}/report.html")
    assert html_report.status_code == 200
    assert "checks passed" in html_report.text
    assert "attachment" in html_report.headers["content-disposition"]
    json_report = client.get(f"/runs/{run_id}/report.json")
    assert json_report.json()["pass_rate_percent"] == 100.0
    assert client.get("/runs/nope/report.html").status_code == 404

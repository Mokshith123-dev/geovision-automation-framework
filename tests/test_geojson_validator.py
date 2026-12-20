import json
from pathlib import Path

from app.services.geojson_validator import compute_bbox, validate_geojson

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def load(name):
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


def test_sample_dataset_is_valid():
    report = validate_geojson(load("hyderabad_landmarks.geojson"))
    assert report["valid"] is True
    assert report["summary"]["feature_count"] == 5
    assert "Charminar" in report["summary"]["placemarks"]
    assert "landmarks" in report["summary"]["layers"]
    assert report["summary"]["bbox"] is not None


def test_out_of_range_coordinates_fail():
    report = validate_geojson(load("invalid_coordinates.geojson"))
    assert report["valid"] is False
    failed = {c["name"] for c in report["checks"] if not c["passed"]}
    assert "coordinates_in_range" in failed


def test_unnamed_placemark_and_missing_layer_fail():
    data = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {},
            "geometry": {"type": "Point", "coordinates": [78.47, 17.36]},
        }],
    }
    report = validate_geojson(data)
    assert report["valid"] is False


def test_declared_bbox_mismatch_fails():
    data = load("hyderabad_landmarks.geojson")
    data["bbox"] = [0.0, 0.0, 1.0, 1.0]
    report = validate_geojson(data)
    failed = {c["name"] for c in report["checks"] if not c["passed"]}
    assert "declared_bbox_matches" in failed


def test_compute_bbox():
    assert compute_bbox([[78.4, 17.3], [78.5, 17.45]]) == [78.4, 17.3, 78.5, 17.45]
    assert compute_bbox([]) is None

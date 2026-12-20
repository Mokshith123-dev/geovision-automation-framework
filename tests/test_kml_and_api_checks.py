from pathlib import Path

from app.services.api_checks import SAMPLE_MAP_CONFIG, validate_map_config
from app.services.kml_validator import validate_kml

SAMPLES = Path(__file__).resolve().parent.parent / "samples"


def test_sample_kml_is_valid():
    report = validate_kml((SAMPLES / "hyderabad_landmarks.kml").read_text(encoding="utf-8"))
    assert report["valid"] is True
    assert report["summary"]["placemark_count"] == 3
    assert "Golconda Fort" in report["summary"]["placemarks"]


def test_broken_xml_fails_cleanly():
    report = validate_kml("<kml><Placemark>")
    assert report["valid"] is False


def test_sample_map_config_is_valid():
    assert validate_map_config(SAMPLE_MAP_CONFIG)["valid"] is True


def test_bad_map_config_fails():
    payload = {
        "center": {"lat": 117.0, "lon": 78.0},
        "zoom": 99,
        "layers": [{"id": "base"}, {"id": "base"}],
        "tile_url_template": "https://tiles.example.com/static.png",
    }
    report = validate_map_config(payload)
    assert report["valid"] is False
    failed = {c["name"] for c in report["checks"] if not c["passed"]}
    assert {"center_in_range", "zoom_in_range", "layer_ids_unique",
            "tile_template_placeholders"} <= failed

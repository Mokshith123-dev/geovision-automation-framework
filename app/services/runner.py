"""Test-case execution engine.

Runs the built-in sample suite: GeoJSON validation, KML validation,
map-config API payload checks, and map-tile image comparison against
generated sample tiles. Each check returns a pass/fail result with a
human-readable detail line, mirroring how an automation framework reports
a test run.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from .api_checks import SAMPLE_MAP_CONFIG, validate_map_config
from .geojson_validator import validate_geojson
from .image_compare import compare_images
from .kml_validator import validate_kml

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "samples"


def _prefix(report: dict, prefix: str) -> list[dict]:
    return [
        {"name": f"{prefix}:{c['name']}", "passed": c["passed"], "detail": c["detail"]}
        for c in report["checks"]
    ]


def make_sample_tile(label: str = "SAMPLE TILE", shift: int = 0) -> bytes:
    """Generate a simple map-tile-like sample image (grid, road, label)."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (256, 256), (232, 240, 224))
    draw = ImageDraw.Draw(image)
    for pos in range(0, 257, 32):  # street grid
        draw.line([(pos, 0), (pos, 256)], fill=(200, 210, 195), width=1)
        draw.line([(0, pos), (256, pos)], fill=(200, 210, 195), width=1)
    draw.line([(0, 190 + shift), (256, 90 + shift)], fill=(245, 200, 110), width=10)  # main road
    draw.ellipse([108, 108, 148, 148], fill=(140, 190, 230))  # water feature
    draw.text((12, 12), label, fill=(60, 60, 60))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def run_sample_suite() -> list[dict]:
    """Execute all sample checks and return flat pass/fail results."""
    results: list[dict] = []

    geojson_path = SAMPLES_DIR / "hyderabad_landmarks.geojson"
    geojson_data = json.loads(geojson_path.read_text(encoding="utf-8"))
    results.extend(_prefix(validate_geojson(geojson_data), "geojson"))

    kml_text = (SAMPLES_DIR / "hyderabad_landmarks.kml").read_text(encoding="utf-8")
    results.extend(_prefix(validate_kml(kml_text), "kml"))

    results.extend(_prefix(validate_map_config(SAMPLE_MAP_CONFIG), "map_api"))

    baseline = make_sample_tile()
    identical = compare_images(baseline, make_sample_tile())
    results.append({
        "name": "image_compare:identical_tile",
        "passed": identical["passed"] and identical["similarity_percent"] == 100.0,
        "detail": f"Identical sample tiles similarity {identical['similarity_percent']}%.",
    })
    shifted = compare_images(baseline, make_sample_tile(shift=40), threshold_percent=99.9)
    results.append({
        "name": "image_compare:changed_tile_detected",
        "passed": not shifted["passed"],
        "detail": f"Shifted-road tile similarity {shifted['similarity_percent']}% "
                  f"(below 99.9% threshold, change detected).",
    })

    invalid = json.loads((SAMPLES_DIR / "invalid_coordinates.geojson").read_text(encoding="utf-8"))
    invalid_report = validate_geojson(invalid)
    results.append({
        "name": "geojson:invalid_coordinates_rejected",
        "passed": not invalid_report["valid"],
        "detail": "Out-of-range coordinates correctly failed validation.",
    })

    return results

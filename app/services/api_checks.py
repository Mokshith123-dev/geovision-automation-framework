"""Checks for map-related REST API responses.

Validates the shape of a typical map-configuration payload (centre, zoom,
layers, tile URL template) such as a mapping frontend would consume.
The sample payload below is served by this app itself at
``GET /sample/map-config`` so the check can run end-to-end locally with no
external service.
"""

from __future__ import annotations

from typing import Any

# Sample payload using only public, well-known Hyderabad coordinates.
SAMPLE_MAP_CONFIG: dict[str, Any] = {
    "center": {"lat": 17.3850, "lon": 78.4867},
    "zoom": 12,
    "layers": [
        {"id": "base", "type": "tile", "visible": True},
        {"id": "landmarks", "type": "vector", "visible": True},
        {"id": "labels", "type": "vector", "visible": True},
    ],
    "tile_url_template": "https://tiles.example.com/{z}/{x}/{y}.png",
    "attribution": "Sample data for demo purposes",
}


def validate_map_config(payload: Any) -> dict:
    """Validate a map-config payload. Returns {valid, checks, summary}."""
    checks: list[dict] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    if not isinstance(payload, dict):
        check("is_json_object", False, "Payload must be a JSON object.")
        return {"valid": False, "checks": checks, "summary": {}}

    center = payload.get("center") or {}
    lat, lon = center.get("lat"), center.get("lon")
    check("center_in_range",
          isinstance(lat, (int, float)) and isinstance(lon, (int, float))
          and -90 <= lat <= 90 and -180 <= lon <= 180,
          f"Center lat={lat}, lon={lon}.")

    zoom = payload.get("zoom")
    check("zoom_in_range", isinstance(zoom, (int, float)) and 0 <= zoom <= 22,
          f"Zoom is {zoom}; expected 0..22.")

    layers = payload.get("layers")
    layer_ids = [layer.get("id") for layer in layers if isinstance(layer, dict)] \
        if isinstance(layers, list) else []
    check("layers_present", len(layer_ids) > 0, f"Layers: {layer_ids or 'none'}.")
    check("layer_ids_unique", len(layer_ids) == len(set(layer_ids)),
          "Layer ids must be unique.")

    template = payload.get("tile_url_template") or ""
    check("tile_template_placeholders",
          all(token in template for token in ("{z}", "{x}", "{y}")),
          f"Tile template: {template or 'missing'}.")

    summary = {"center": center, "zoom": zoom, "layers": layer_ids}
    return {"valid": all(c["passed"] for c in checks), "checks": checks, "summary": summary}

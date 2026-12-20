"""GeoJSON validation: structure, coordinate ranges, bounding box, placemarks, layers.

Coordinates follow the GeoJSON spec order: [longitude, latitude].
Valid longitude is -180..180, valid latitude is -90..90.
"""

from __future__ import annotations

from typing import Any, Iterable

SUPPORTED_GEOMETRIES = {"Point", "LineString", "Polygon", "MultiPoint", "MultiLineString", "MultiPolygon"}


def _iter_positions(coords: Any) -> Iterable[list]:
    """Yield every [lon, lat, ...] position from nested coordinate arrays."""
    if isinstance(coords, (list, tuple)):
        if coords and all(isinstance(v, (int, float)) for v in coords[:2]) and len(coords) >= 2 \
                and not isinstance(coords[0], (list, tuple)):
            yield list(coords)
        else:
            for item in coords:
                yield from _iter_positions(item)


def compute_bbox(positions: list[list]) -> list[float] | None:
    if not positions:
        return None
    lons = [p[0] for p in positions]
    lats = [p[1] for p in positions]
    return [min(lons), min(lats), max(lons), max(lats)]


def validate_geojson(data: Any) -> dict:
    """Validate a GeoJSON object. Returns {valid, checks, summary}."""
    checks: list[dict] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    if not isinstance(data, dict):
        check("is_json_object", False, "GeoJSON root must be a JSON object.")
        return {"valid": False, "checks": checks, "summary": {}}

    root_type = data.get("type")
    check("root_type", root_type in {"FeatureCollection", "Feature"},
          f"Root type is {root_type!r}; expected FeatureCollection or Feature.")

    if root_type == "FeatureCollection":
        features = data.get("features")
        check("features_present", isinstance(features, list) and len(features) > 0,
              f"{len(features) if isinstance(features, list) else 0} feature(s) found.")
        features = features if isinstance(features, list) else []
    elif root_type == "Feature":
        features = [data]
    else:
        features = []

    positions: list[list] = []
    placemark_names: list[str] = []
    layers: set[str] = set()
    geometry_types: set[str] = set()
    unnamed = 0
    bad_geometry = 0

    for feature in features:
        if not isinstance(feature, dict):
            bad_geometry += 1
            continue
        geometry = feature.get("geometry") or {}
        gtype = geometry.get("type")
        if gtype in SUPPORTED_GEOMETRIES:
            geometry_types.add(gtype)
            positions.extend(_iter_positions(geometry.get("coordinates")))
        else:
            bad_geometry += 1
        props = feature.get("properties") or {}
        name = props.get("name")
        if name:
            placemark_names.append(str(name))
        else:
            unnamed += 1
        if props.get("layer"):
            layers.add(str(props["layer"]))

    check("geometry_types_supported", bad_geometry == 0 and bool(geometry_types),
          f"Geometry types: {sorted(geometry_types) or 'none'}; unsupported/missing: {bad_geometry}.")
    check("positions_present", len(positions) > 0, f"{len(positions)} coordinate position(s) found.")

    out_of_range = [p for p in positions if not (-180 <= p[0] <= 180 and -90 <= p[1] <= 90)]
    check("coordinates_in_range", len(out_of_range) == 0,
          "All longitudes in -180..180 and latitudes in -90..90."
          if not out_of_range else f"{len(out_of_range)} position(s) out of range, e.g. {out_of_range[0]}.")

    bbox = compute_bbox(positions)
    declared = data.get("bbox")
    if declared is not None and bbox is not None:
        matches = isinstance(declared, list) and len(declared) == 4 and all(
            abs(float(d) - c) < 1e-6 for d, c in zip(declared, bbox)
        )
        check("declared_bbox_matches", matches,
              f"Declared bbox {declared} vs computed {[round(v, 6) for v in bbox]}.")
    else:
        check("bounding_box_computable", bbox is not None,
              f"Computed bbox (minLon, minLat, maxLon, maxLat): "
              f"{[round(v, 6) for v in bbox] if bbox else None}.")

    check("placemarks_named", unnamed == 0 and bool(placemark_names),
          f"{len(placemark_names)} named placemark(s), {unnamed} unnamed.")
    check("layers_present", len(layers) > 0,
          f"Layers: {sorted(layers) or 'none declared'}.")

    summary = {
        "feature_count": len(features),
        "position_count": len(positions),
        "geometry_types": sorted(geometry_types),
        "placemarks": placemark_names,
        "layers": sorted(layers),
        "bbox": [round(v, 6) for v in bbox] if bbox else None,
    }
    return {"valid": all(c["passed"] for c in checks), "checks": checks, "summary": summary}

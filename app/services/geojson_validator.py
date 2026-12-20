"""GeoJSON validation: structure, coordinate ranges, bounding box, placemarks, layers.

Coordinates follow the GeoJSON spec order: [longitude, latitude].
Valid longitude is -180..180, valid latitude is -90..90.
"""

from __future__ import annotations

from typing import Any, Iterable

from .geo_math import coordinate_precision, find_duplicates, pairwise_distances, route_length_km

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
    named_points: list[dict] = []
    routes: list[dict] = []
    missing_layer = 0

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
        else:
            missing_layer += 1
        coords = geometry.get("coordinates")
        if gtype == "Point" and name and isinstance(coords, (list, tuple)) and len(coords) >= 2:
            named_points.append({"name": str(name), "coordinates": [coords[0], coords[1]],
                                 "layer": props.get("layer"), "category": props.get("category")})
        if gtype == "LineString" and isinstance(coords, list) and len(coords) >= 2:
            routes.append({"name": str(name or "unnamed route"),
                           "length_km": round(route_length_km(coords), 3),
                           "segments": len(coords) - 1})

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
    check("layer_completeness", missing_layer == 0 and bool(features),
          f"{len(features) - missing_layer}/{len(features)} feature(s) declare a layer.")

    duplicates = find_duplicates(placemark_names, [p["coordinates"] for p in named_points])
    check("no_duplicate_placemarks",
          not duplicates["duplicate_names"] and not duplicates["duplicate_coordinates"],
          f"Duplicate names: {duplicates['duplicate_names'] or 'none'}; "
          f"duplicate coordinates: {duplicates['duplicate_coordinates'] or 'none'}.")

    precision = coordinate_precision(positions)
    check("coordinate_precision", precision["min_decimal_places"] >= 2,
          f"Coordinate precision min {precision['min_decimal_places']} / "
          f"max {precision['max_decimal_places']} decimal places "
          f"(average {precision['average_decimal_places']}).")

    distances = pairwise_distances(named_points)
    check("placemark_distances_computed", len(distances) > 0,
          (f"Nearest: {distances[0]['from']} → {distances[0]['to']} "
           f"{distances[0]['distance_km']} km; farthest: {distances[-1]['from']} → "
           f"{distances[-1]['to']} {distances[-1]['distance_km']} km (Haversine).")
          if distances else "Fewer than two named point placemarks.")

    check("route_length_computed", all(r["length_km"] > 0 for r in routes),
          "; ".join(f"{r['name']}: {r['length_km']} km over {r['segments']} segment(s)"
                    for r in routes) or "No LineString routes in dataset.")

    summary = {
        "feature_count": len(features),
        "position_count": len(positions),
        "geometry_types": sorted(geometry_types),
        "placemarks": placemark_names,
        "layers": sorted(layers),
        "bbox": [round(v, 6) for v in bbox] if bbox else None,
        "named_points": named_points,
        "distances_km": distances,
        "routes": routes,
        "duplicates": duplicates,
        "coordinate_precision": precision,
    }
    return {"valid": all(c["passed"] for c in checks), "checks": checks, "summary": summary}

"""KML validation: placemarks and their coordinates.

KML coordinates are written as ``longitude,latitude[,altitude]`` tuples
separated by whitespace, inside ``<coordinates>`` elements.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def validate_kml(text: str) -> dict:
    """Validate KML text. Returns {valid, checks, summary}."""
    checks: list[dict] = []

    def check(name: str, passed: bool, detail: str = "") -> None:
        checks.append({"name": name, "passed": bool(passed), "detail": detail})

    try:
        root = ET.fromstring(text or "")
    except ET.ParseError as exc:
        check("well_formed_xml", False, f"XML parse error: {exc}")
        return {"valid": False, "checks": checks, "summary": {}}

    check("well_formed_xml", True, f"Root element: {_local(root.tag)}.")
    check("root_is_kml", _local(root.tag) == "kml", f"Root element is {_local(root.tag)!r}.")

    placemarks: list[str] = []
    positions: list[list[float]] = []
    unnamed = 0
    bad_coords = 0

    for element in root.iter():
        if _local(element.tag) != "Placemark":
            continue
        name = None
        coords_text = None
        for child in element.iter():
            if _local(child.tag) == "name" and child.text and name is None:
                name = child.text.strip()
            if _local(child.tag) == "coordinates" and child.text:
                coords_text = child.text.strip()
        if name:
            placemarks.append(name)
        else:
            unnamed += 1
        if coords_text:
            for token in coords_text.split():
                parts = token.split(",")
                try:
                    lon, lat = float(parts[0]), float(parts[1])
                    positions.append([lon, lat])
                except (ValueError, IndexError):
                    bad_coords += 1

    check("placemarks_present", len(placemarks) + unnamed > 0,
          f"{len(placemarks) + unnamed} placemark(s) found.")
    check("placemarks_named", unnamed == 0 and bool(placemarks),
          f"{len(placemarks)} named, {unnamed} unnamed.")
    check("coordinates_parseable", bad_coords == 0 and bool(positions),
          f"{len(positions)} coordinate(s) parsed, {bad_coords} malformed.")

    out_of_range = [p for p in positions if not (-180 <= p[0] <= 180 and -90 <= p[1] <= 90)]
    check("coordinates_in_range", len(out_of_range) == 0,
          "All longitudes in -180..180 and latitudes in -90..90."
          if not out_of_range else f"{len(out_of_range)} coordinate(s) out of range.")

    bbox = None
    if positions:
        bbox = [min(p[0] for p in positions), min(p[1] for p in positions),
                max(p[0] for p in positions), max(p[1] for p in positions)]

    summary = {
        "placemark_count": len(placemarks) + unnamed,
        "placemarks": placemarks,
        "position_count": len(positions),
        "bbox": [round(v, 6) for v in bbox] if bbox else None,
    }
    return {"valid": all(c["passed"] for c in checks), "checks": checks, "summary": summary}

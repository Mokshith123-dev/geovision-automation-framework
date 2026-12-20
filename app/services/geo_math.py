"""Geospatial math helpers: distances, route lengths, duplicates, precision.

Coordinates are GeoJSON order: [longitude, latitude] in decimal degrees.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Iterable

EARTH_RADIUS_KM = 6371.0088


def haversine_km(a: list[float], b: list[float]) -> float:
    """Great-circle distance in km between two [lon, lat] positions."""
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlon, dlat = lon2 - lon1, lat2 - lat1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def route_length_km(positions: Iterable[list[float]]) -> float:
    """Total length of a LineString path in km (sum of segment distances)."""
    pts = list(positions)
    return sum(haversine_km(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def pairwise_distances(named_points: list[dict]) -> list[dict]:
    """All pairwise distances between named points, sorted nearest first."""
    pairs = []
    for i in range(len(named_points)):
        for j in range(i + 1, len(named_points)):
            a, b = named_points[i], named_points[j]
            pairs.append({
                "from": a["name"], "to": b["name"],
                "distance_km": round(haversine_km(a["coordinates"], b["coordinates"]), 3),
            })
    return sorted(pairs, key=lambda p: p["distance_km"])


def find_duplicates(names: list[str], points: list[list[float]]) -> dict:
    """Duplicate placemark names and duplicate point coordinates."""
    name_counts = Counter(n.strip().lower() for n in names)
    coord_counts = Counter((round(p[0], 6), round(p[1], 6)) for p in points)
    return {
        "duplicate_names": sorted(n for n, c in name_counts.items() if c > 1),
        "duplicate_coordinates": [list(c) for c, n in coord_counts.items() if n > 1],
    }


def coordinate_precision(positions: list[list[float]]) -> dict:
    """Decimal-place precision of coordinates (min / max / average)."""
    def decimals(value: float) -> int:
        text = repr(float(value))
        return len(text.split(".")[1].rstrip("0")) if "." in text else 0

    values = [decimals(v) for p in positions for v in p[:2]]
    if not values:
        return {"min_decimal_places": 0, "max_decimal_places": 0, "average_decimal_places": 0.0}
    return {
        "min_decimal_places": min(values),
        "max_decimal_places": max(values),
        "average_decimal_places": round(sum(values) / len(values), 2),
    }

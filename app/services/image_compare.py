"""Map-tile / screenshot comparison basics with Pillow.

Compares two images pixel-by-pixel and reports a similarity percentage.
This is the same idea used in visual regression testing of map rendering:
render the same view twice (or against a baseline) and flag when the
pixels drift beyond a threshold. OCR of map labels is optional and only
runs when pytesseract plus the Tesseract binary are available.
"""

from __future__ import annotations

import io
import shutil


def compare_images(baseline: bytes, candidate: bytes, threshold_percent: float = 95.0) -> dict:
    """Compare two images. Returns similarity metrics and pass/fail."""
    from PIL import Image, ImageChops

    base = Image.open(io.BytesIO(baseline)).convert("RGB")
    cand = Image.open(io.BytesIO(candidate)).convert("RGB")
    same_size = base.size == cand.size
    if not same_size:
        cand = cand.resize(base.size)

    diff = ImageChops.difference(base, cand)
    histogram = diff.histogram()  # 256 bins per channel (R, G, B)
    total_pixels = base.size[0] * base.size[1]
    weighted = sum(value * count for channel in range(3)
                   for value, count in enumerate(histogram[channel * 256:(channel + 1) * 256]))
    mean_abs_diff = weighted / (total_pixels * 3) if total_pixels else 0.0
    similarity = max(0.0, 100.0 * (1.0 - mean_abs_diff / 255.0))

    return {
        "same_size": same_size,
        "similarity_percent": round(similarity, 2),
        "mean_absolute_difference": round(mean_abs_diff, 4),
        "passed": similarity >= threshold_percent,
        "threshold_percent": threshold_percent,
    }


def extract_image_text(data: bytes) -> tuple[str, str]:
    """Optional OCR for map labels; clean fallback when unavailable."""
    if shutil.which("tesseract") is None:
        return "", "ocr-unavailable"
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        return "", "ocr-unavailable"
    try:
        return pytesseract.image_to_string(Image.open(io.BytesIO(data))).strip(), "ocr"
    except Exception:
        return "", "ocr-unavailable"


def detect_shapes(data: bytes) -> dict:
    """Basic shape/region detection on a map-tile image.

    Counts connected regions of the dominant non-background colours
    (roads, water, parks in the sample tiles) using a flood-fill over a
    downscaled image. A lightweight stand-in for the shape-detection step
    in visual map testing; production work used ML/CV models.
    """
    from PIL import Image

    image = Image.open(io.BytesIO(data)).convert("RGB").resize((64, 64))
    pixels = image.load()
    background = pixels[0, 0]
    visited = set()
    regions = 0
    region_sizes = []
    for y in range(64):
        for x in range(64):
            if (x, y) in visited or pixels[x, y] == background:
                continue
            regions += 1
            colour = pixels[x, y]
            stack, size = [(x, y)], 0
            while stack:
                cx, cy = stack.pop()
                if (cx, cy) in visited or not (0 <= cx < 64 and 0 <= cy < 64):
                    continue
                if pixels[cx, cy] != colour:
                    continue
                visited.add((cx, cy))
                size += 1
                stack.extend([(cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)])
            region_sizes.append(size)
    return {
        "region_count": regions,
        "largest_regions": sorted(region_sizes, reverse=True)[:5],
        "method": "colour-region flood fill on downscaled tile (demo)",
    }

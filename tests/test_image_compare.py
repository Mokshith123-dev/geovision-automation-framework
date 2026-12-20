from app.services.image_compare import compare_images
from app.services.runner import make_sample_tile


def test_identical_tiles_are_100_percent_similar():
    tile = make_sample_tile()
    result = compare_images(tile, tile)
    assert result["similarity_percent"] == 100.0
    assert result["passed"] is True
    assert result["same_size"] is True


def test_changed_tile_is_detected():
    result = compare_images(
        make_sample_tile(), make_sample_tile(shift=40), threshold_percent=99.9
    )
    assert result["similarity_percent"] < 99.9
    assert result["passed"] is False


def test_detect_shapes_finds_tile_regions():
    from app.services.image_compare import detect_shapes

    result = detect_shapes(make_sample_tile())
    assert result["region_count"] > 0
    assert result["largest_regions"]

"""Unit tests for utility_scripting_geometry functions."""

from unittest.mock import MagicMock

from PIL import Image

from modules.shared.src.scripting.utility_scripting_geometry import (
    extract_bbox,
    layer_alpha,
    oriented_extent,
    sanitize_name,
    tight_content_bbox,
)


def test_sanitize_name():
    assert sanitize_name("Layer 1\x00\x1f\n") == "Layer 1"
    assert sanitize_name("  trimmed  ") == "trimmed"
    assert sanitize_name(None) == ""


def test_extract_bbox():
    assert extract_bbox(None) == (0, 0, 0, 0)
    assert extract_bbox((10, 20, 110, 220)) == (10, 20, 100, 200)
    assert extract_bbox((100, 100, 50, 50)) == (100, 100, 0, 0)


def test_layer_alpha_handles_exceptions():
    layer = MagicMock()
    layer.bbox = None
    layer.topil.side_effect = AttributeError
    assert layer_alpha(layer) is None


def test_tight_content_bbox_with_mock():
    layer = MagicMock()
    img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    # Draw a 20x20 opaque square from (10, 10) to (30, 30)
    for x in range(10, 30):
        for y in range(10, 30):
            img.putpixel((x, y), (255, 0, 0, 255))
    layer.topil.return_value = img
    layer.bbox = (50, 50, 150, 150)

    left, top, width, height = tight_content_bbox(layer)
    assert left == 60  # 50 + 10
    assert top == 60  # 50 + 10
    assert width == 20
    assert height == 20


def test_oriented_extent_with_mock():
    layer = MagicMock()
    img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    for x in range(10, 40):
        for y in range(20, 30):
            img.putpixel((x, y), (255, 0, 0, 255))
    layer.topil.return_value = img
    layer.bbox = (0, 0, 100, 100)

    major, minor, _angle = oriented_extent(layer)
    assert major > 0
    assert minor > 0

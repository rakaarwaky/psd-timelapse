"""
Tujuan:
    Provide unit tests for Spatial and remaining Value Objects using real Taxonomy models.
Masalah:
    Precision errors in spatial coordinates can lead to rendering artifacts.
Solusi:
    Implement comprehensive tests for SpatialCoordinate, Viewport, and BoundingBox.
"""

from decimal import Decimal

from src.bootstrap._03_testing.test_domain_bridge import (
    BoundingBox,
    SpatialCoordinate,
    SpatialDimension,
    Viewport,
)


class TestSpatialCoordinate:
    def test_precision_clamping(self):
        c = SpatialCoordinate(1.2345678, 2.3456789, precision=4)
        assert c.x == Decimal("1.2346")  # Quantized
        assert c.y == Decimal("2.3457")
        assert c.z == Decimal("0.0000")

    def test_arithmetic(self):
        c1 = SpatialCoordinate(10, 10)
        c2 = SpatialCoordinate(5, 5)

        assert (c1 + c2).x == Decimal("15.000000")
        assert (c1 - c2).y == Decimal("5.000000")
        assert (c1 * 2).x == Decimal("20.000000")

    def test_magnitude_distance(self):
        c = SpatialCoordinate(3, 4)
        assert c.magnitude == Decimal("5.000000")

        c2 = SpatialCoordinate(6, 8)
        assert c.distance_to(c2) == Decimal("5.000000")

    def test_factories(self):
        assert SpatialCoordinate.zero().is_origin
        assert SpatialCoordinate.one().x == 1


class TestViewport:
    def test_dimension_area(self):
        dim = SpatialDimension(width=1920, height=1080, depth=0, unit="px")
        assert dim.area == 1920 * 1080
        assert dim.aspect_ratio == Decimal("1920") / Decimal("1080")

    def test_bounding_box_to_rect(self):
        bb = BoundingBox(
            min_point=SpatialCoordinate(0, 0),
            max_point=SpatialCoordinate(100, 50),
            coordinate_space="canvas",
        )
        rect = bb.to_rect()
        assert rect.x == 0.0
        assert rect.width == 100.0
        assert rect.height == 50.0

    def test_viewport_validation(self):
        dim = SpatialDimension(1920, 1080, 0, "px")
        vp = Viewport(
            id="main",
            position=SpatialCoordinate.zero(),
            dimensions=dim,
            zoom_level=1.0,
            coordinate_space="screen",
            constraints=[],
            children=[],
        )
        assert vp.validate().is_valid

        # Invalid zoom
        vp_invalid = Viewport(
            id="bad",
            position=SpatialCoordinate.zero(),
            dimensions=dim,
            zoom_level=0,
            coordinate_space="screen",
            constraints=[],
            children=[],
        )
        assert not vp_invalid.validate().is_valid

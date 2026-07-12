"""
Tujuan:
    Provide unit tests for Visual Value Objects using real Taxonomy models.
Masalah:
    Visual logic like color conversion and opacity arithmetic needs strict verification to ensure rendering consistency.
Solusi:
    Implement comprehensive tests for BlendMode, Color, Opacity, and Resolution.
"""

import pytest

from src.bootstrap._03_testing.test_domain_bridge import (
    BlendMode,
    BlendModeCatalog,
    Color,
    Opacity,
    Resolution,
    VisualPassType,
)


class TestBlendMode:
    def test_invariants(self):
        assert BlendMode.SCREEN.is_light_blend
        assert BlendMode.MULTIPLY.is_dark_blend
        assert not BlendMode.MULTIPLY.is_light_blend

    def test_catalog_metadata(self):
        assert BlendModeCatalog.to_category(BlendMode.MULTIPLY) == "Darken"
        assert "min(Src, Dst)" in BlendModeCatalog.to_formula(BlendMode.DARKEN)
        assert BlendModeCatalog.validate_commutative(BlendMode.ADD)
        assert not BlendModeCatalog.validate_commutative(BlendMode.NORMAL)

    def test_serialization(self):
        meta = BlendModeCatalog.to_dict(BlendMode.SCREEN)
        assert meta["mode"] == "screen"
        assert meta["category"] == "Lighten"


class TestVisualPassType:
    def test_properties(self):
        assert VisualPassType.DEPTH.is_geometric
        assert VisualPassType.SHADOW.is_lighting
        assert not VisualPassType.BEAUTY.is_geometric


class TestColor:
    def test_creation_clamping(self):
        c = Color(300, -10, 50, 260)
        assert c.r == 255
        assert c.g == 0
        assert c.b == 50
        assert c.a == 255

    def test_hex_conversion(self):
        c = Color.from_hex("#FF0000")
        assert c == Color(255, 0, 0, 255)
        assert c.to_hex() == "#FF0000"

        c2 = Color.from_hex("#00FF0080")
        assert c2.a == 0x80
        assert c2.to_hex(include_alpha=True) == "#00FF0080"

    def test_lerp(self):
        c1 = Color(0, 0, 0)
        c2 = Color(255, 255, 255)
        res = c1.lerp(c2, 0.5)
        assert res.r == 127
        assert res.g == 127
        assert res.b == 127

    def test_presets(self):
        assert Color.RED == Color(255, 0, 0)
        assert Color.TRANSPARENT == Color(0, 0, 0, 0)


class TestOpacity:
    def test_creation_clamping(self):
        assert Opacity(1.5).value == 1.0
        assert Opacity(-0.5).value == 0.0

    def test_conversions(self):
        o = Opacity.from_percentage(50)
        assert o.value == 0.5
        assert o.as_255 == 127

        o2 = Opacity.from_255(255)
        assert o2.is_opaque
        assert not o2.is_transparent

    def test_arithmetic(self):
        o1 = Opacity(0.4)
        o2 = Opacity(0.3)
        assert (o1 + o2).value == pytest.approx(0.7)
        assert (o1 - o2).value == pytest.approx(0.1)
        assert (o1 * 2).value == pytest.approx(0.8)
        assert (o1 / 2).value == pytest.approx(0.2)

    def test_blend(self):
        o1 = Opacity(0.0)
        o2 = Opacity(1.0)
        assert o1.calculate_blend(o2, 0.5).value == 0.5


class TestResolution:
    def test_creation(self):
        res = Resolution(1920, 1080)
        assert res.width == 1920
        assert res.aspect_ratio == pytest.approx(16 / 9)
        assert res.area == 1920 * 1080

    def test_presets(self):
        assert Resolution.FULL_HD.width == 1920
        assert Resolution.FULL_HD.is_standard
        assert Resolution(1280, 720).preset_name == "720p HD"

    def test_orientations(self):
        landscape = Resolution(1920, 1080)
        portrait = Resolution(1080, 1920)
        assert landscape.is_landscape
        assert portrait.is_portrait
        assert Resolution(100, 100).is_square

    def test_scaling(self):
        res = Resolution(1000, 1000)
        assert res.scale(0.5) == Resolution(500, 500)

    def test_fit_within(self):
        # 16:9 4K
        source = Resolution(3840, 2160)
        # Target 1080p
        fitted = source.fit_within(1920, 1080)
        assert fitted == Resolution(1920, 1080)

        # Non-matching aspect ratio
        fitted2 = source.fit_within(1000, 1000)
        # Should fit by height to keep aspect ratio
        # 1000 / 3840 = 0.2604
        # 1000 / 2160 = 0.4629
        # Min ratio is 0.2604 -> width=1000, height=562
        assert fitted2.width == 1000
        assert fitted2.height == 562

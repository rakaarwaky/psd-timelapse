"""Unit tests for CapabilitiesPsdToolsAdapter z-order mapping and tight content bbox.

Regression guards:
- z-order swap bug: psd-tools yields layers bottom-to-top; the topmost layer
  must NOT be classified as BACKGROUND. (UT-PA-01 to UT-PA-05)
- tight content bbox: classification must use the inked extent (alpha > 0),
  not the full layer bbox, so transparent padding does not distort the
  aspect ratio. (UT-PA-10, UT-PA-11)
"""

import unittest

from PIL import Image

from modules.scripting.src.capabilities_psdtools_adapter import (
    CapabilitiesPsdToolsAdapter,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    PsdLayerDataVO,
    ZLayer,
)


class _FakeLayer:
    """Minimal stand-in for a psd-tools layer with a composited RGBA image."""

    def __init__(self, bbox, draw_streak):
        self.bbox = bbox  # (left, top, right, bottom)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if draw_streak == "horizontal":
            # wide streak in the middle rows, transparent padding top/bottom
            for y in range(h // 2 - 5, h // 2 + 5):
                for x in range(5, w - 5):
                    img.putpixel((x, y), (255, 255, 255, 255))
        elif draw_streak == "square":
            for y in range(h):
                for x in range(w):
                    img.putpixel((x, y), (255, 255, 255, 255))
        self._img = img

    def composite(self, *args, **kwargs):
        return self._img

    def topil(self, *args, **kwargs):
        return self._img


class TestZLayerMapping(unittest.TestCase):
    """UT-PA-01 to UT-PA-05: document-order index -> visual ZLayer."""

    def test_ut_pa_01_first_index_is_bottom(self):
        """UT-PA-01: index 0 (first in psd-tools list) maps to BOTTOM."""
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._z_layer_for_index(0, 4), ZLayer.BOTTOM
        )

    def test_ut_pa_02_last_index_is_topmost(self):
        """UT-PA-02: last index maps to TOPMOST (visually highest layer)."""
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._z_layer_for_index(3, 4), ZLayer.TOPMOST
        )

    def test_ut_pa_03_middle_index_is_middle(self):
        """UT-PA-03: interior indices map to MIDDLE."""
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._z_layer_for_index(1, 4), ZLayer.MIDDLE
        )
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._z_layer_for_index(2, 4), ZLayer.MIDDLE
        )

    def test_ut_pa_04_single_layer_is_background(self):
        """UT-PA-04: a single layer maps to BOTTOM (background, owner ruling 2026-09-15)."""
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._z_layer_for_index(0, 1), ZLayer.BOTTOM
        )

    def test_ut_pa_05_topmost_not_background(self):
        """UT-PA-05: the topmost layer must NOT map to BOTTOM (root-cause guard)."""
        num_layers = 4
        topmost_idx = num_layers - 1
        self.assertNotEqual(
            CapabilitiesPsdToolsAdapter._z_layer_for_index(topmost_idx, num_layers),
            ZLayer.BOTTOM,
        )


class TestTightContentBbox(unittest.TestCase):
    """UT-PA-10/11: inked extent, not full bbox, drives the aspect ratio."""

    def test_ut_pa_10_horizontal_streak_in_square_bbox(self):
        """UT-PA-10: padded horizontal streak -> wide content bbox (~9:1)."""
        # Full bbox is square 100x100 at doc offset (100,100).
        fake = _FakeLayer((100, 100, 200, 200), "horizontal")
        adapter = CapabilitiesPsdToolsAdapter.__new__(CapabilitiesPsdToolsAdapter)
        cl, ct, cw, ch = adapter._tight_content_bbox(fake)
        self.assertEqual((cl, ct), (105, 145))  # doc offset + in-image extent start
        self.assertGreater(cw, 80)  # streak spans almost full width
        self.assertLess(ch, 20)  # streak is thin in height
        self.assertGreater(cw / max(ch, 1), 3.0)  # horizontal dominant

    def test_ut_pa_11_square_layer_content_matches_bbox(self):
        """UT-PA-11: fully-inked square -> content equals full bbox."""
        fake = _FakeLayer((50, 60, 150, 160), "square")
        adapter = CapabilitiesPsdToolsAdapter.__new__(CapabilitiesPsdToolsAdapter)
        cl, ct, cw, ch = adapter._tight_content_bbox(fake)
        self.assertEqual((cl, ct, cw, ch), (50, 60, 100, 100))


class TestPsdLayerDataVOContentFields(unittest.TestCase):
    """DTO carries the tight content bbox alongside the full bbox."""

    def test_content_fields_default_to_zero(self):
        dto = PsdLayerDataVO(
            name="x",
            layer_id="l1",
            is_visible=True,
            left=0,
            top=0,
            width=10,
            height=10,
            opacity=255,
            blend_mode_key="norm",
        )
        self.assertEqual(
            (dto.content_left, dto.content_top, dto.content_width, dto.content_height),
            (0, 0, 0, 0),
        )

    def test_content_fields_set(self):
        dto = PsdLayerDataVO(
            name="x",
            layer_id="l1",
            is_visible=True,
            left=0,
            top=0,
            width=10,
            height=10,
            opacity=255,
            blend_mode_key="norm",
            content_left=2,
            content_top=3,
            content_width=4,
            content_height=5,
        )
        self.assertEqual(dto.content_width, 4)
        self.assertEqual(dto.content_height, 5)


class TestNameSanitization(unittest.TestCase):
    """Export-tool artifacts must be stripped once at the parse boundary."""

    def test_ut_pa_30_null_bytes_and_edge_whitespace_removed(self):
        """UT-PA-30: 'pants\\x00' -> 'pants' (real fixture artifact)."""
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._sanitize_name("pants\x00"), "pants"
        )

    def test_ut_pa_31_meaningful_content_preserved(self):
        """UT-PA-31: case, inner spaces, and unicode survive untouched."""
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._sanitize_name("Design Left 前景"),
            "Design Left 前景",
        )

    def test_ut_pa_32_control_chars_and_trim(self):
        """UT-PA-32: control range \\x00-\\x1f/\\x7f removed, edges trimmed."""
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._sanitize_name("\x07 design \x1f center \x7f"),
            "design  center",
        )

    def test_ut_pa_33_empty_falls_back_to_caller(self):
        """UT-PA-33: empty/None sanitizes to '' so caller applies fallback."""
        self.assertEqual(CapabilitiesPsdToolsAdapter._sanitize_name(None), "")
        self.assertEqual(CapabilitiesPsdToolsAdapter._sanitize_name(""), "")
        self.assertEqual(CapabilitiesPsdToolsAdapter._sanitize_name("\x00\x00"), "")


class TestOrientedExtent(unittest.TestCase):
    """Oriented (rotation-invariant) extent must recover elongation that the
    axis-aligned bbox inflates away for a tilted streak."""

    def _rotated_streak_layer(self, angle_deg, length=400, thick=40):
        pad = length
        w = h = int(pad * 2)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        cx, cy = w // 2, h // 2
        for y in range(cy - thick // 2, cy + thick // 2):
            for x in range(cx - length // 2, cx + length // 2):
                img.putpixel((x, y), (255, 255, 255, 255))
        return img.rotate(angle_deg, expand=False, resample=Image.NEAREST)

    def test_ut_pa_20_rotated_streak_oriented_ratio(self):
        """UT-PA-20: a 10:1 streak rotated 45 deg -> AABB ~square, oriented ~10:1."""
        fake = type("L", (), {})()
        fake.bbox = (0, 0, 800, 800)
        fake.topil = lambda *a, **k: self._rotated_streak_layer(45)
        adapter = CapabilitiesPsdToolsAdapter.__new__(CapabilitiesPsdToolsAdapter)
        major, minor, angle = adapter._oriented_extent(fake)
        self.assertGreater(major, 0)
        self.assertGreater(minor, 0)
        self.assertGreater(major / max(minor, 1), 2.0)
        self.assertTrue(min(abs(angle - 45), abs(angle - 135)) < 15)

    def test_ut_pa_21_square_layer_oriented_roughly_1(self):
        """UT-PA-21: fully-inked square -> oriented ratio ~1."""
        fake = type("L", (), {})()
        fake.bbox = (0, 0, 200, 200)
        fake.topil = lambda *a, **k: Image.new("RGBA", (200, 200), (255, 255, 255, 255))
        adapter = CapabilitiesPsdToolsAdapter.__new__(CapabilitiesPsdToolsAdapter)
        major, minor, _angle = adapter._oriented_extent(fake)
        self.assertLess(major / max(minor, 1), 1.5)


class TestPsdValidation(unittest.TestCase):
    """FR-001 validation errors must be explicit and actionable."""

    def test_rejects_psb_extension(self):
        from unittest.mock import patch

        adapter = CapabilitiesPsdToolsAdapter()
        with (
            patch("os.path.isfile", return_value=True),
            self.assertRaisesRegex(ValueError, "Only .psd is supported"),
        ):
            adapter.validate_psd("drawing.psb")

    def test_rejects_pdd_extension(self):
        from unittest.mock import patch

        adapter = CapabilitiesPsdToolsAdapter()
        with (
            patch("os.path.isfile", return_value=True),
            self.assertRaisesRegex(ValueError, "Only .psd is supported"),
        ):
            adapter.validate_psd("drawing.pdd")

    def test_missing_input_raises_file_not_found(self):
        adapter = CapabilitiesPsdToolsAdapter()
        with self.assertRaisesRegex(FileNotFoundError, "PSD file not found"):
            adapter.validate_psd("missing.psd")

    def test_layer_alpha_oversized_bounds_degrade_to_none(self):
        """A bounding box over MAX_LAYER_RASTER_PIXELS skips topil entirely."""
        from modules.shared.src.scripting.taxonomy_scripting_constant import (
            MAX_LAYER_RASTER_PIXELS,
        )

        class _OversizedBboxLayer:
            name = "big"
            # 200000 x 400 = 80,000,000 px, above the 64,000,000 cap.
            bbox = (0, 0, 200_000, 400)
            visible = True
            opacity = 255
            layer_id = 1
            calls: list[str] = []

            def is_group(self) -> bool:
                return False

            def topil(self, *args: object, **kwargs: object) -> object:
                type(self).calls.append("topil")
                raise AssertionError("topil must not run on an oversized bbox")

        adapter = CapabilitiesPsdToolsAdapter()
        result = adapter._layer_alpha(_OversizedBboxLayer())
        self.assertIsNone(result)
        self.assertLess(MAX_LAYER_RASTER_PIXELS, 200_000 * 400)
        self.assertEqual(_OversizedBboxLayer.calls, [])


class TestPsdValidation(unittest.TestCase):
    """FR-001 validation errors must be explicit and actionable."""

    def test_ut_pa_40_zero_bounds_layer_stops_with_actionable_error(self):
        """UT-PA-40: a layer without usable bounds stops with a named error."""

        class _ZeroBboxLayer:
            name = "\x00bad\x00"
            bbox = (10, 10, 10, 10)
            visible = True
            opacity = 255
            layer_id = 7

            def is_group(self):
                return False

        adapter = CapabilitiesPsdToolsAdapter()
        with self.assertRaisesRegex(ValueError, "no usable bounds") as ctx:
            adapter._process_layers([_ZeroBboxLayer()], [], parent_id=None, depth=0)
        self.assertIn("bad", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()

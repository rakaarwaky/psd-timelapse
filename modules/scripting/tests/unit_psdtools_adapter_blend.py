"""Unit tests for the psd-tools adapter's blend-mode key mapping.

Covers plan §8.1: the 4-byte PSD blend-mode tag -> shared ``BlendMode.value``
round-trips. In psd-tools the 4-byte tag is the *value* of the bytes-backed
``BlendMode`` enum (e.g. ``BlendMode.NORMAL.value == b"norm"``), so a
``SimpleNamespace`` carrying a bytes ``.value`` keeps the test runnable without
psd-tools installed.

Also pins the FX-only ``_mask_texture_path`` gate, the method-vs-property
``has_real`` regression (a missing attribute or a property resolving to
``False`` both mean "no real mask"), and the DTO -> LayerVO carry-through of
``blend_mode`` / ``mask_texture_path`` in ``load_psd_for_input``.
"""

import unittest
from types import SimpleNamespace

from modules.scripting.src.capabilities_psdtools_adapter import (
    CapabilitiesPsdToolsAdapter,
)
from modules.scripting.src.utility_scripting_psdtools_helpers import _blend_mode_key
from modules.shared.src.common.taxonomy_common_vo import BlendMode
from modules.shared.src.taxonomy_scripting_vo import (
    LayerId,
    PsdLayerDataVO,
)


def _tag(key: str) -> SimpleNamespace:
    """A stand-in psd-tools BlendMode carrying the bytes tag as ``.value``."""
    return SimpleNamespace(name="stand-in", value=key.encode("latin-1"))


class TestBlendModeKeyMapping(unittest.TestCase):
    """UT-PA-B1..B6: 4-byte key -> shared BlendMode.value table."""

    def test_known_keys_round_trip_to_shared_values(self):
        expected = {
            "norm": "normal",
            "mul ": "multiply",  # NOTE: 4-byte key has a trailing space
            "idiv": "color_burn",
            "scrn": "screen",
            "over": "overlay",
        }
        for key, shared in expected.items():
            self.assertEqual(_blend_mode_key(_tag(key)), shared, key)

    def test_unknown_key_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(_tag("xxxx")), "normal")

    def test_real_unmapped_dissolve_tag_maps_to_normal(self):
        # DISSOLVE (b"diss") is a real psd-tools tag outside the table; the
        # adapter degrades it to normal rather than raising.
        self.assertEqual(_blend_mode_key(_tag("diss")), "normal")

    def test_missing_value_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(object()), "normal")

    def test_none_falls_back_to_normal(self):
        self.assertEqual(_blend_mode_key(None), "normal")


class TestMaskTexturePath(unittest.TestCase):
    """Pin the FX-only mask gate and the has_real() read (regression guard
    for the method-vs-property slip and the missing-attribute slip)."""

    @staticmethod
    def _layer(name: str, mask: object) -> SimpleNamespace:
        return SimpleNamespace(name=name, mask=mask)

    def _assert_mask(self, name: str, mask: object, expected: str | None) -> None:
        self.assertEqual(
            CapabilitiesPsdToolsAdapter._mask_texture_path(
                self._layer(name, mask), "layer_3"
            ),
            expected,
        )

    def test_fx_layer_with_real_enabled_mask_gets_marker(self):
        self._assert_mask(
            "[FX]6", SimpleNamespace(has_real=lambda: True, disabled=False), "layer_3-mask.png"
        )

    def test_fx_layer_with_non_real_mask_gets_none(self):
        self._assert_mask(
            "[FX]6",
            SimpleNamespace(has_real=lambda: False, disabled=False),
            None,
        )

    def test_fx_layer_with_disabled_mask_gets_none(self):
        self._assert_mask(
            "[FX]6",
            SimpleNamespace(has_real=lambda: True, disabled=True),
            None,
        )

    def test_non_fx_layer_ignores_mask(self):
        self._assert_mask(
            "sycan-front-shirt",
            SimpleNamespace(has_real=lambda: True, disabled=False),
            None,
        )

    def test_fx_layer_without_mask_gets_none(self):
        self._assert_mask("[FX]2", None, None)

    def test_mask_bare_object_degrades_to_no_mask(self):
        # A mask with no has_real attribute (a plain object or a bare
        # SimpleNamespace) must mean "no real mask", not "unverified".
        self._assert_mask("[FX]6", object(), None)
        self._assert_mask("[FX]6", SimpleNamespace(), None)

    def test_property_style_has_real_false_stand_in(self):
        # Regression guard for the mirror slip: a stand-in exposing has_real
        # as a @property resolving to False (not a method). Property access
        # yields a raw bool, so a missing attribute or a False property must
        # both read as "no real mask".
        class _PropertyMask:
            disabled = False

            @property
            def has_real(self) -> bool:
                return False

        self._assert_mask("[FX]6", _PropertyMask(), None)


class TestLoadPsdCarriesBlendAndMask(unittest.TestCase):
    """UT-PA-VO: load_psd_for_input carries blend/mask DTO fields into LayerVO."""

    @staticmethod
    def _dto() -> PsdLayerDataVO:
        return PsdLayerDataVO(
            name="sycan-front-shirt",
            layer_id="layer_3",
            is_visible=True,
            left=0,
            top=0,
            width=100,
            height=80,
            opacity=255,
            blend_mode_key="multiply",
            mask_texture_path="layer_3-mask.png",
        )

    def test_load_psd_carries_blend_mode_and_mask_into_layer_vo(self):
        adapter = CapabilitiesPsdToolsAdapter()
        dto = self._dto()
        # Drive the DTO->VO seam directly (the call load_psd_for_input makes
        # per layer) so the test does not depend on a real PSD.
        vo = adapter._layer_vo_for_dto(dto, 0, 1)
        self.assertIs(vo.blend_mode, BlendMode.MULTIPLY)
        self.assertEqual(vo.mask_texture_path, "layer_3-mask.png")
        self.assertEqual(vo.layer_id, LayerId("layer_3"))


if __name__ == "__main__":
    unittest.main()

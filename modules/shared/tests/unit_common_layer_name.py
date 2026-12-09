"""Unit tests for the shared layer-name inspection helpers."""

import unittest

from modules.compositor.src.taxonomy_compositor_constant import ANIMATED_TEXTURE_TYPES
from modules.scripting.src.taxonomy_scripting_vo import RevealStyleVO
from modules.shared.src.utility_common_layer_name import is_fx_layer


class TestIsFxLayer(unittest.TestCase):
    """Pin the FX-name predicate against raw or cleaned layer names."""

    def test_positive_fx_names(self):
        for name in (
            "[FX]1",
            "[FX]2",
            "[FX]3",
            "[FX]4",
            "[FX]5",
            "[FX]6",
            "[fx]1",
            "[FX]",
        ):
            self.assertTrue(is_fx_layer(name), name)

    def test_negative_names(self):
        for name in ("fx", "FX", "[fx-other]", "layer", "background", ""):
            self.assertFalse(is_fx_layer(name), name)

    def test_normalization_of_padded_and_mixed_case_names(self):
        self.assertTrue(is_fx_layer(" [FX]3 "))
        self.assertTrue(is_fx_layer("[Fx]2"))

    def test_animated_texture_guard_excludes_none(self):
        self.assertNotIn(RevealStyleVO.NONE, ANIMATED_TEXTURE_TYPES)


if __name__ == "__main__":
    unittest.main()

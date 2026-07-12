"""Unit tests for AdapterPsdTools z-order mapping.

Regression guard for the z-order swap bug: psd-tools yields layers in document
order (top-to-bottom), which is the REVERSE of visual z-order. The last layer in
the list is the visually TOPMOST layer, and index 0 is the BOTTOM layer. A
reversed mapping would misclassify the topmost layer as BACKGROUND (animation_type
"none") in the generated manifest.

Test IDs: UT-PA-01 to UT-PA-04.
"""

import unittest

from modules.scripting.src.infrastructure_psdtools_adapter import _z_layer_for_index
from modules.shared.src.common.taxonomy_base_vo import ZLayer


class TestZLayerMapping(unittest.TestCase):
    """UT-PA-01 to UT-PA-04: document-order index -> visual ZLayer."""

    def test_ut_pa_01_first_index_is_bottom(self):
        """UT-PA-01: index 0 (first in psd-tools list) maps to BOTTOM."""
        self.assertEqual(_z_layer_for_index(0, 4), ZLayer.BOTTOM)

    def test_ut_pa_02_last_index_is_topmost(self):
        """UT-PA-02: last index maps to TOPMOST (visually highest layer)."""
        self.assertEqual(_z_layer_for_index(3, 4), ZLayer.TOPMOST)

    def test_ut_pa_03_middle_index_is_middle(self):
        """UT-PA-03: interior indices map to MIDDLE."""
        self.assertEqual(_z_layer_for_index(1, 4), ZLayer.MIDDLE)
        self.assertEqual(_z_layer_for_index(2, 4), ZLayer.MIDDLE)

    def test_ut_pa_04_single_layer_is_middle(self):
        """UT-PA-04: a single layer is MIDDLE, never forced to BACKGROUND."""
        self.assertEqual(_z_layer_for_index(0, 1), ZLayer.MIDDLE)

    def test_ut_pa_05_topmost_not_background(self):
        """UT-PA-05: the topmost layer must NOT map to BOTTOM (root-cause guard)."""
        num_layers = 4
        topmost_idx = num_layers - 1
        self.assertNotEqual(_z_layer_for_index(topmost_idx, num_layers), ZLayer.BOTTOM)


if __name__ == "__main__":
    unittest.main()

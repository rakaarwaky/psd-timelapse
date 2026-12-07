"""Unit tests for active CapabilitiesLayerClassifier decisions."""

import unittest

from modules.scripting.src.capabilities_layer_classifier import (
    CapabilitiesLayerClassifier,
)
from modules.shared.src.common.taxonomy_common_vo import Bounds, Opacity
from modules.shared.src.common.utility_common_layer_name import is_fx_layer
from modules.shared.src.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    RevealStyleVO,
    ZLayer,
)


def _layer(
    width: float,
    height: float,
    z_layer: ZLayer = ZLayer.MIDDLE,
    name: str = "layer",
) -> LayerVO:
    """Build a minimal layer for capability tests."""
    return LayerVO(
        layer_id=LayerId(name),
        name=name,
        z_layer=z_layer,
        bounds=Bounds(x=0, y=0, width=width, height=height),
        opacity=Opacity(1.0),
    )


class TestLayerClassifier(unittest.TestCase):
    """Verify the two supported animated modes and static background."""

    def test_background_is_none(self):
        result = CapabilitiesLayerClassifier.classify_layer(
            _layer(1500, 1500, ZLayer.BOTTOM)
        )
        self.assertEqual(result.reveal_style, RevealStyleVO.NONE)
        self.assertEqual(result.motion, "")
        self.assertEqual(result.source_direction, "")

    def test_elongated_layer_is_brush(self):
        result = CapabilitiesLayerClassifier.classify_layer(_layer(600, 100))
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH)
        self.assertEqual(result.motion, "horizontal")

    def test_standard_layer_is_drag(self):
        result = CapabilitiesLayerClassifier.classify_layer(_layer(200, 200))
        self.assertEqual(result.reveal_style, RevealStyleVO.DRAG)
        self.assertEqual(result.motion, "vertical")

    def test_fx_layer_is_none(self):
        for name in ("[FX]3", "[FX]", "[fx]1"):
            result = CapabilitiesLayerClassifier.classify_layer(
                _layer(200, 100, name=name)
            )
            self.assertEqual(result.reveal_style, RevealStyleVO.NONE, name)
            self.assertEqual(result.category, "FX", name)
            self.assertEqual(result.motion, "", name)
            self.assertEqual(result.source_direction, "", name)
            self.assertEqual(result.reason, "FX layer (always-on, no motion)", name)

    def test_fx_bottom_layer_precedes_background(self):
        result = CapabilitiesLayerClassifier.classify_layer(
            _layer(200, 100, ZLayer.BOTTOM, name="[FX]1")
        )
        self.assertEqual(result.category, "FX")
        sibling = CapabilitiesLayerClassifier.classify_layer(
            _layer(200, 100, ZLayer.BOTTOM, name="sycan-front-shirt")
        )
        self.assertEqual(sibling.category, "BACKGROUND")

    def test_fx_predicate_rejects_non_fx_names(self):
        for name in (
            "fx", "FX", "[fx-other]", "layer", "background", "sycan-front-shirt"
        ):
            self.assertFalse(is_fx_layer(name), name)

    def test_standard_element_layer_stays_animated(self):
        result = CapabilitiesLayerClassifier.classify_layer(
            _layer(200, 100, name="sycan-front-shirt")
        )
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH)
        self.assertEqual(result.category, "sycan-front-shirt")
        self.assertEqual(result.motion, "horizontal")
        self.assertEqual(result.source_direction, "left")


if __name__ == "__main__":
    unittest.main()

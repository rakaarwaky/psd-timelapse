"""Unit tests for active LayerClassifier decisions."""

import unittest

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import (
    LayerName,
    LayerOpacity,
    LayerVisibility,
)

from modules.scripting.src.capabilities_layer_classifier import LayerClassifier
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.common.taxonomy_common_vo import BlendMode, Bounds, LayerId
from modules.shared.src.scripting.taxonomy_scripting_vo import RevealStyleVO


def _layer(width: float, height: float, z_layer: ZLayer = ZLayer.MIDDLE) -> VisualLayer:
    """Build a minimal layer for capability tests."""
    return VisualLayer(
        layer_id=LayerId("layer"),
        name=LayerName(value="layer"),
        z_layer=z_layer,
        bounds=Bounds(x=0, y=0, width=width, height=height),
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


class TestLayerClassifier(unittest.TestCase):
    """Verify the two supported animated modes and static background."""

    def test_background_is_none(self):
        result = LayerClassifier.classify_layer(_layer(1500, 1500, ZLayer.BOTTOM))
        self.assertEqual(result.reveal_style, RevealStyleVO.NONE)
        self.assertEqual(result.motion, "")
        self.assertEqual(result.source_direction, "")

    def test_elongated_layer_is_brush(self):
        result = LayerClassifier.classify_layer(_layer(600, 100))
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH)
        self.assertEqual(result.motion, "horizontal")

    def test_standard_layer_is_drag(self):
        result = LayerClassifier.classify_layer(_layer(200, 200))
        self.assertEqual(result.reveal_style, RevealStyleVO.DRAG)
        self.assertEqual(result.motion, "vertical")


if __name__ == "__main__":
    unittest.main()

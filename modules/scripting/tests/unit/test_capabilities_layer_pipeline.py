"""Unit tests for active LayerPipeline decisions."""

import unittest

from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.common.taxonomy_common_vo import BlendMode, Bounds, LayerId
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO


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


class TestLayerPipeline(unittest.TestCase):
    """Verify the two supported animated modes and static background."""

    def test_background_is_none(self):
        result = LayerPipeline.classify_layer(_layer(1500, 1500, ZLayer.BOTTOM))
        self.assertEqual(result.reveal_style, RevealStyleVO.NONE)
        self.assertEqual(result.motion, "")
        self.assertEqual(result.source_direction, "")

    def test_elongated_layer_is_brush(self):
        result = LayerPipeline.classify_layer(_layer(600, 100))
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH)
        self.assertEqual(result.motion, "horizontal")

    def test_standard_layer_is_drag(self):
        result = LayerPipeline.classify_layer(_layer(200, 200))
        self.assertEqual(result.reveal_style, RevealStyleVO.DRAG)
        self.assertEqual(result.motion, "vertical")

    def test_duration_is_defined_by_animation_mode(self):
        self.assertEqual(LayerPipeline.calculate_duration(_layer(600, 100)).seconds, 2.5)
        self.assertEqual(LayerPipeline.calculate_duration(_layer(200, 150)).seconds, 3.0)
        self.assertEqual(
            LayerPipeline.calculate_duration(_layer(1500, 1500, ZLayer.BOTTOM)).seconds,
            0.0,
        )


if __name__ == "__main__":
    unittest.main()

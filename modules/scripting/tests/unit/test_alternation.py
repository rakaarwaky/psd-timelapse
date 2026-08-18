"""Regression tests for deterministic Scripting layer classification."""

import unittest

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import (
    LayerName,
    LayerOpacity,
    LayerVisibility,
)

from modules.scripting.src.agent_scripting_orchestrator import ScriptingOrchestrator
from modules.scripting.src.capabilities_layer_classifier import LayerClassifier
from modules.scripting.src.capabilities_timeline_calculator import TimelineCalculator
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.common.taxonomy_common_vo import BlendMode, Bounds, LayerId


def _make(name: str, width: float, height: float, z_layer: ZLayer, angle_degrees: float = 0.0) -> VisualLayer:
    """Build a minimal visual layer for deterministic classification tests."""
    return VisualLayer(
        layer_id=LayerId(name),
        name=LayerName(value=name),
        z_layer=z_layer,
        bounds=Bounds(x=0, y=0, width=width, height=height, angle_degrees=angle_degrees),
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


class TestDeterministicDirections(unittest.TestCase):
    """Verify the only active Scripting direction rules."""

    def setUp(self) -> None:
        self.agent = ScriptingOrchestrator(object(), LayerClassifier(), TimelineCalculator(), object())

    def test_background_is_static_and_semantic_directions_are_stable(self):
        layers = [
            _make("design left", 600, 100, ZLayer.MIDDLE),
            _make("mockup only hoodie", 1500, 1500, ZLayer.BOTTOM),
            _make("design right", 600, 100, ZLayer.TOP),
            _make("design center", 100, 600, ZLayer.TOPMOST),
        ]

        results = self.agent.classify_layers(sorted(layers, key=lambda layer: layer.z_layer.value))
        by_name = {result.category: result for result in results}

        self.assertEqual(by_name["BACKGROUND"].reveal_style.value, "none")
        self.assertEqual(by_name["design left"].source_direction, "left")
        self.assertEqual(by_name["design right"].source_direction, "right")
        self.assertEqual(by_name["design center"].source_direction, "top")

    def test_diagonal_brush_classification_is_preserved(self):
        diagonal = _make("diagonal design", 600, 100, ZLayer.TOP, angle_degrees=45.0)
        result = LayerClassifier.classify_layer(diagonal)
        self.assertEqual(result.reveal_style.value, "brush")
        self.assertEqual(result.motion, "diagonal")
        self.assertEqual(result.source_direction, "bottom-left")


if __name__ == "__main__":
    unittest.main()

    def test_side_name_does_not_override_vertical_content_geometry(self):
        vertical_side = _make("design right", 100, 600, ZLayer.TOP)

        result = LayerClassifier.classify_layer(vertical_side)

        self.assertEqual(result.reveal_style.value, "brush")
        self.assertEqual(result.motion, "vertical")
        self.assertEqual(result.source_direction, "top")

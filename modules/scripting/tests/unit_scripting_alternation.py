"""Regression tests for deterministic Scripting layer classification."""

import unittest
from unittest.mock import MagicMock

from modules.scripting.src.agent_scripting_orchestrator import ScriptingOrchestrator
from modules.scripting.src.capabilities_layer_classifier import (
    CapabilitiesLayerClassifier,
)
from modules.scripting.src.capabilities_scripting_runner import ScriptingCapability
from modules.scripting.src.capabilities_timeline_calculator import (
    CapabilitiesTimelineCalculator,
)
from modules.scripting.src.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    ZLayer,
)
from modules.shared.src.taxonomy_common_vo import Bounds, Opacity


def _make(
    name: str, width: float, height: float, z_layer: ZLayer, angle_degrees: float = 0.0
) -> LayerVO:
    """Build a minimal visual layer for deterministic classification tests."""
    return LayerVO(
        layer_id=LayerId(name),
        name=name,
        z_layer=z_layer,
        bounds=Bounds(
            x=0, y=0, width=width, height=height, angle_degrees=angle_degrees
        ),
        opacity=Opacity(1.0),
    )


class TestDeterministicDirections(unittest.TestCase):
    """Verify the only active Scripting direction rules."""

    def setUp(self) -> None:
        layer_classifier = CapabilitiesLayerClassifier()
        timeline_calculator = CapabilitiesTimelineCalculator()
        capability = ScriptingCapability(
            psd_adapter=MagicMock(),
            layer_classifier=layer_classifier,
            timeline_calculator=timeline_calculator,
            manifest_writer=MagicMock(),
        )
        psd_input = MagicMock()
        psd_input.load_psd_for_input.return_value = []
        psd_input.validate_psd.return_value = None
        psd_input.get_psd_info.return_value = {"width": 0, "height": 0, "has_layers": False}
        self.agent = ScriptingOrchestrator(
            psd_input=psd_input,
            capability=capability,
        )

    def test_background_is_static_and_semantic_directions_are_stable(self):
        layers = [
            _make("design left", 600, 100, ZLayer.MIDDLE),
            _make("mockup only hoodie", 1500, 1500, ZLayer.BOTTOM),
            _make("design right", 600, 100, ZLayer.TOP),
            _make("design center", 100, 600, ZLayer.TOPMOST),
        ]

        results = self.agent.classify_layers(
            sorted(layers, key=lambda layer: layer.z_layer.value)
        )
        by_name = {result.category: result for result in results}

        self.assertEqual(by_name["BACKGROUND"].reveal_style.value, "none")
        self.assertEqual(by_name["design left"].source_direction, "left")
        self.assertEqual(by_name["design right"].source_direction, "right")
        self.assertEqual(by_name["design center"].source_direction, "top")

    def test_diagonal_brush_classification_is_preserved(self):
        diagonal = _make("diagonal design", 600, 100, ZLayer.TOP, angle_degrees=45.0)
        result = CapabilitiesLayerClassifier.classify_layer(diagonal)
        self.assertEqual(result.reveal_style.value, "brush")
        self.assertEqual(result.motion, "diagonal")
        self.assertEqual(result.source_direction, "bottom-left")

    # Was orphaned inside the `if __name__ == "__main__":` block after
    # unittest.main() — unreachable by pytest and by direct execution alike.
    def test_side_name_does_not_override_vertical_content_geometry(self):
        vertical_side = _make("design right", 100, 600, ZLayer.TOP)
        result = CapabilitiesLayerClassifier.classify_layer(vertical_side)
        self.assertEqual(result.reveal_style.value, "brush")
        self.assertEqual(result.motion, "vertical")
        self.assertEqual(result.source_direction, "top")


if __name__ == "__main__":
    unittest.main()

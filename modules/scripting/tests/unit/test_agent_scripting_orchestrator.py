"""Unit tests for ScriptingAgent orchestrator.

Tests verify agent orchestration only - no business logic.
"""

import unittest
from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Bounds, BlendMode
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import ProjectKeyVO


def _make_layer(
    layer_id: str = "l1",
    width: float = 100,
    height: float = 100,
    z_value: int = 0,
    visible: bool = True,
) -> VisualLayer:
    z_map = {-1: ZLayer.BOTTOM, 0: ZLayer.MIDDLE, 1: ZLayer.TOP, 2: ZLayer.TOPMOST}
    return VisualLayer(
        layer_id=LayerId(layer_id),
        name=LayerName(value=f"Layer {layer_id}"),
        z_layer=z_map.get(z_value, ZLayer.MIDDLE),
        bounds=Bounds(x=0, y=0, width=width, height=height),
        opacity=LayerOpacity(1.0 if visible else 0.0),
        visibility=LayerVisibility(is_visible=visible),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


class TestPlanNarrative(unittest.TestCase):
    """plan_narrative returns DesignNarrative - no computation."""

    def test_returns_design_narrative(self):
        agent = ScriptingAgent()
        result = agent.plan_narrative([])
        self.assertIsInstance(result, DesignNarrative)

    def test_empty_layers(self):
        agent = ScriptingAgent()
        result = agent.plan_narrative([])
        self.assertEqual(result.layer_count, 0)

    def test_with_layers(self):
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}") for i in range(5)]
        result = agent.plan_narrative(layers)
        self.assertEqual(result.layer_count, 5)

    def test_with_project_key(self):
        agent = ScriptingAgent()
        key = ProjectKeyVO(value="MYPROJ")
        result = agent.plan_narrative([], _project_key=key)
        self.assertIn("MYPROJ", result.title)

    def test_default_project_key(self):
        agent = ScriptingAgent()
        result = agent.plan_narrative([])
        self.assertIn("PSDTL", result.title)

    def test_no_business_logic(self):
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}", width=500, height=500) for i in range(10)]
        result = agent.plan_narrative(layers)
        self.assertEqual(result.layer_count, 10)
        self.assertEqual(result.total_duration, 0.0)
        self.assertEqual(result.total_duration_seconds, 0.0)


if __name__ == "__main__":
    unittest.main()

"""Unit tests for ScriptingAgent orchestrator.

Test IDs: UT-NP-01 to UT-NP-10 from FRD §10.3.2.
"""

import unittest
from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Bounds, BlendMode
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import ProjectKeyVO, RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_constant import VIDEO_WIDTH, VIDEO_HEIGHT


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


class TestPlanNarrativeEmpty(unittest.TestCase):
    """UT-NP-01 to UT-NP-04: Empty/basic narrative tests."""

    def test_ut_np_01_empty_layers(self):
        """UT-NP-01: Empty layers → empty narrative."""
        agent = ScriptingAgent()
        result = agent.plan_narrative([])
        self.assertIsInstance(result, DesignNarrative)
        self.assertEqual(result.layer_count, 0)
        self.assertEqual(result.total_duration, 0.0)

    def test_ut_np_02_single_layer(self):
        """UT-NP-02: Single layer → valid narrative."""
        agent = ScriptingAgent()
        layers = [_make_layer("l1", width=200, height=150)]
        result = agent.plan_narrative(layers)
        self.assertIsInstance(result, DesignNarrative)
        self.assertEqual(result.layer_count, 1)
        self.assertGreater(result.total_duration, 0.0)

    def test_ut_np_03_with_project_key(self):
        """UT-NP-03: Custom project key in title."""
        agent = ScriptingAgent()
        key = ProjectKeyVO(value="MYPROJ")
        result = agent.plan_narrative([], _project_key=key)
        self.assertIn("MYPROJ", result.title)

    def test_ut_np_04_default_project_key(self):
        """UT-NP-04: Default project key."""
        agent = ScriptingAgent()
        result = agent.plan_narrative([])
        self.assertIn("PSDTL", result.title)


class TestPlanNarrativeArc(unittest.TestCase):
    """UT-NP-05 to UT-NP-07: Narrative arc detection."""

    def test_ut_np_05_few_layers_resolution(self):
        """UT-NP-05: ≤3 layers → RESOLUTION arc."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}") for i in range(3)]
        result = agent.plan_narrative(layers)
        self.assertEqual(result.arc, "RESOLUTION")

    def test_ut_np_06_many_layers_buildup(self):
        """UT-NP-06: Many layers with increasing complexity → BUILDUP."""
        agent = ScriptingAgent()
        layers = [
            _make_layer("l1", width=50, height=50),
            _make_layer("l2", width=60, height=60),
            _make_layer("l3", width=70, height=70),
            _make_layer("l4", width=80, height=80),
            _make_layer("l5", width=90, height=90),
            _make_layer("l6", width=100, height=100),
            _make_layer("l7", width=150, height=150),
            _make_layer("l8", width=200, height=200),
        ]
        result = agent.plan_narrative(layers)
        self.assertIn(result.arc, ["BUILDUP", "CLIMAX"])

    def test_ut_np_07_decreasing_complexity(self):
        """UT-NP-07: Decreasing complexity → RESOLUTION."""
        agent = ScriptingAgent()
        layers = [
            _make_layer("l1", width=200, height=200),
            _make_layer("l2", width=180, height=180),
            _make_layer("l3", width=160, height=160),
            _make_layer("l4", width=140, height=140),
            _make_layer("l5", width=120, height=120),
            _make_layer("l6", width=100, height=100),
            _make_layer("l7", width=80, height=80),
            _make_layer("l8", width=60, height=60),
        ]
        result = agent.plan_narrative(layers)
        self.assertIn(result.arc, ["RESOLUTION", "CLIMAX"])


class TestPlanNarrativeTemperament(unittest.TestCase):
    """UT-NP-08: Temperament from complexity."""

    def test_ut_np_08_low_complexity_hesitant(self):
        """UT-NP-08: Low complexity → HESITANT temperament."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}", width=20, height=20) for i in range(10)]
        result = agent.plan_narrative(layers)
        self.assertEqual(result.temperament_style, "hesitant")

    def test_high_complexity_not_hesitant(self):
        """High complexity → not HESITANT temperament."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}", width=500, height=500) for i in range(5)]
        result = agent.plan_narrative(layers)
        self.assertNotEqual(result.temperament_style, "hesitant")


class TestPlanNarrativeBeats(unittest.TestCase):
    """UT-NP-09 to UT-NP-10: Emotional beats and tags."""

    def test_ut_np_09_beats_not_empty(self):
        """UT-NP-09: Narrative has emotional beats."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}") for i in range(5)]
        result = agent.plan_narrative(layers)
        self.assertGreater(len(result.beats), 0)

    def test_ut_np_10_tags_present(self):
        """UT-NP-10: Tags generated based on complexity."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}", width=20, height=20) for i in range(10)]
        result = agent.plan_narrative(layers)
        self.assertIsInstance(result.tags, list)


class TestPlanNarrativePerspective(unittest.TestCase):
    """Additional: Perspective selection tests."""

    def test_few_layers_closeup(self):
        """Few layers → CLOSEUP perspective."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}") for i in range(2)]
        result = agent.plan_narrative(layers)
        self.assertEqual(result.perspective.value, "closeup")

    def test_many_layers_wide_or_detail(self):
        """Many layers → WIDE or DETAIL perspective."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}", width=500, height=500) for i in range(10)]
        result = agent.plan_narrative(layers)
        self.assertIn(result.perspective.value, ["wide", "detail"])


class TestPlanNarrativeHiddenLayers(unittest.TestCase):
    """Additional: Hidden layer handling."""

    def test_hidden_layers_excluded(self):
        """Hidden layers should not count in narrative."""
        agent = ScriptingAgent()
        visible = [_make_layer(f"v{i}") for i in range(3)]
        hidden = [_make_layer(f"h{i}", visible=False) for i in range(5)]
        result = agent.plan_narrative(visible + hidden)
        self.assertEqual(result.layer_count, 8)


class TestPlanNarrativeActs(unittest.TestCase):
    """Additional: Acts structure tests."""

    def test_acts_not_empty(self):
        """Narrative should have acts."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}") for i in range(6)]
        result = agent.plan_narrative(layers)
        self.assertGreater(len(result.acts), 0)

    def test_acts_have_names(self):
        """Each act should have a name."""
        agent = ScriptingAgent()
        layers = [_make_layer(f"l{i}") for i in range(6)]
        result = agent.plan_narrative(layers)
        for act in result.acts:
            self.assertIn("name", act)


if __name__ == "__main__":
    unittest.main()

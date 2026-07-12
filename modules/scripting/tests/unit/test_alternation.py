"""Tests for alternating source direction in classify_layers.

Rule:
- Layers processed bottom -> top.
- Background (z=BOTTOM) kept in output as 'none' (not animated).
- First animated layer per axis: random source.
- Next layer with same motion axis: opposite source (left<->right, top<->bottom).
"""

import unittest
import random

from modules.scripting.src.agent_scripting_orchestrator import (
    ScriptingAgent,
    _random_source,
    _OPPOSITE,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Bounds, BlendMode
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import (
    LayerName,
    LayerOpacity,
    LayerVisibility,
)
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline


def _make(layer_id, width, height, z_value, angle_degrees=0.0):
    z_map = {-1: ZLayer.BOTTOM, 0: ZLayer.MIDDLE, 1: ZLayer.TOP, 2: ZLayer.TOPMOST}
    return VisualLayer(
        layer_id=LayerId(layer_id),
        name=LayerName(value=layer_id),
        z_layer=z_map[z_value],
        bounds=Bounds(x=0, y=0, width=width, height=height, angle_degrees=angle_degrees),
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


def _fake_classify(layer):
    return LayerPipeline.classify_layer(layer)


class TestAlternation(unittest.TestCase):
    def test_random_source_alternates_per_axis(self):
        random.seed(1)
        # Two horizontal layers -> opposite sources; first random.
        a = _random_source("horizontal")
        b = _OPPOSITE[a]
        self.assertIn(a, ("left", "right"))
        self.assertEqual(_OPPOSITE[a], b)

    def test_classify_layers_alternates_bottom_to_top(self):
        random.seed(42)
        agent = ScriptingAgent()
        agent.wire(classify_fn=_fake_classify)
        # bottom (MIDDLE) horizontal, top (TOP) vertical, topmost (TOPMOST) horizontal
        layers = [
            _make("top", 100, 600, 1),  # vertical (BRUSH), z=TOP
            _make("bottom", 600, 100, 0),  # horizontal, z=MIDDLE
            _make("topmost", 600, 100, 2),  # horizontal, z=TOPMOST
            _make("bg", 1920, 1080, -1),  # BACKGROUND -> kept as 'none', not animated
        ]
        results = agent.classify_layers(layers)
        # BG kept at bottom (z=BOTTOM) as 'none'; animated layers bottom -> top.
        self.assertEqual(
            [r.category for r in results], ["BACKGROUND", "bottom", "top", "topmost"]
        )
        # BG is none, no motion/source.
        bg = results[0]
        self.assertEqual(bg.reveal_style.value, "none")
        self.assertEqual(bg.motion, "")
        self.assertEqual(bg.source_direction, "")
        # First animated (bottom, horizontal) random; next horizontal (topmost) opposite
        by_cat = {r.category: r for r in results}
        self.assertIn(by_cat["bottom"].source_direction, ("left", "right"))
        self.assertEqual(
            by_cat["topmost"].source_direction,
            _OPPOSITE[by_cat["bottom"].source_direction],
        )
        # vertical layer (top) gets its own axis pool, independent
        self.assertIn(by_cat["top"].source_direction, ("top", "bottom"))

    def test_diagonal_elongated_layer_is_brush_diagonal(self):
        # Elongated (ratio 2.3) and tilted ~45/135 deg -> DIAGONAL BRUSH that
        # follows the object's true elongation axis (per product decision:
        # brush must follow the object, drag stays 4-direction only).
        diag_45 = _make("d45", 600, 100, 1, angle_degrees=45.0)
        diag_135 = _make("d135", 600, 100, 1, angle_degrees=135.0)
        r45 = LayerPipeline.classify_layer(diag_45)
        r135 = LayerPipeline.classify_layer(diag_135)
        self.assertEqual(r45.reveal_style.value, "brush")
        self.assertEqual(r135.reveal_style.value, "brush")
        self.assertEqual(r45.motion, "diagonal")
        self.assertEqual(r135.motion, "diagonal")
        # ~45deg -> bottom-left; ~135deg -> bottom-right (corner mapping).
        self.assertEqual(r45.source_direction, "bottom-left")
        self.assertEqual(r135.source_direction, "bottom-right")

    def test_cardinal_elongated_layer_is_brush(self):
        # Elongated and axis-aligned -> BRUSH (horizontal/vertical).
        horiz = _make("h", 600, 100, 1, angle_degrees=2.0)
        vert = _make("v", 100, 600, 1, angle_degrees=88.0)
        self.assertEqual(LayerPipeline.classify_layer(horiz).reveal_style.value, "brush")
        self.assertEqual(LayerPipeline.classify_layer(vert).reveal_style.value, "brush")
        self.assertEqual(LayerPipeline.classify_layer(horiz).motion, "horizontal")
        self.assertEqual(LayerPipeline.classify_layer(vert).motion, "vertical")


if __name__ == "__main__":
    unittest.main()

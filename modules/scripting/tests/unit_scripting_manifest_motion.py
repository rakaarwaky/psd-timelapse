"""Unit tests for reveal/animation axis fields (FR 1.4).

Rule (per product decision):
- DRAG  -> uses a motion axis plus deterministic source direction.
- BRUSH -> uses motion and a reveal direction for the compositor mask.
- NONE  -> has no motion or source direction.
"""

import dataclasses
import unittest

from modules.scripting.src.capabilities_layer_classifier import (
    CapabilitiesLayerClassifier,
)
from modules.scripting.src.capabilities_scripting_manifest_writer import (
    CapabilitiesScriptingManifestWriter,
)
from modules.scripting.src.taxonomy_scripting_entity import TimelineEntity
from modules.scripting.src.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    ManifestContextVO,
    RevealStyleVO,
    TimelineAction,
    ZLayer,
)
from modules.shared.src.taxonomy_common_vo import (
    Bounds,
    FrameRate,
    Opacity,
    Rect2D,
)


def _make_visual_layer(layer_id="l1", width=100, height=100, z_value=0) -> LayerVO:
    z_map = {-1: ZLayer.BOTTOM, 0: ZLayer.MIDDLE, 1: ZLayer.TOP, 2: ZLayer.TOPMOST}
    return LayerVO(
        layer_id=LayerId(layer_id),
        name=f"Layer {layer_id}",
        z_layer=z_map.get(z_value, ZLayer.MIDDLE),
        bounds=Bounds(x=0, y=0, width=width, height=height),
        opacity=Opacity(1.0),
    )


class TestClassifyAxisFields(unittest.TestCase):
    """Reveal axis: DRAG uses direction, BRUSH uses motion."""

    def test_classify_horizontal_texture_motion(self):
        """Wide layer (>2:1) -> BRUSH + motion 'horizontal', no direction."""
        layer = _make_visual_layer(width=600, height=100)
        result = CapabilitiesLayerClassifier.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH.value)
        self.assertEqual(result.motion, "horizontal")
        self.assertEqual(result.source_direction, "left")

    def test_classify_vertical_texture_motion(self):
        """Tall layer (<1:2) -> BRUSH + motion 'vertical', source 'top'."""
        layer = _make_visual_layer(width=100, height=600)
        result = CapabilitiesLayerClassifier.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH.value)
        self.assertEqual(result.motion, "vertical")
        self.assertEqual(result.source_direction, "top")

    def test_classify_standard_drag_uses_direction(self):
        """Square-ish element -> DRAG + motion 'vertical', source 'top'."""
        layer = _make_visual_layer(width=200, height=150)
        result = CapabilitiesLayerClassifier.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.DRAG.value)
        self.assertEqual(result.source_direction, "top")
        self.assertEqual(result.motion, "vertical")

    def test_classify_background_uses_direction(self):
        """Background layer -> NONE with no motion or source direction."""
        layer = _make_visual_layer(width=1920, height=1080, z_value=-1)
        result = CapabilitiesLayerClassifier.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.NONE.value)
        self.assertEqual(result.source_direction, "")
        self.assertEqual(result.motion, "")


class TestManifestAxisEmission(unittest.TestCase):
    """Manifest writer emits direction (DRAG) and motion (BRUSH) correctly."""

    def test_manifest_emits_direction_and_motion(self):
        writer = CapabilitiesScriptingManifestWriter()
        timeline = TimelineEntity(
            actions=[
                TimelineAction(
                    layer_id="l1",
                    start_time=0.0,
                    duration=2.0,
                    reveal_style=RevealStyleVO.BRUSH,
                    motion="horizontal",
                    source_direction="left",
                ),
                TimelineAction(
                    layer_id="l2",
                    start_time=2.5,
                    duration=3.0,
                    reveal_style=RevealStyleVO.DRAG,
                    motion="vertical",
                    source_direction="top",
                ),
            ]
        )
        manifest = writer.generate_manifest(
            timeline,
            context=ManifestContextVO(
                layer_bounds={
                    "l1": Rect2D(x=10.0, y=20.0, width=100.0, height=80.0),
                    "l2": Rect2D(x=200.0, y=120.0, width=60.0, height=140.0),
                },
                fps=FrameRate(fps=30.0),
            ),
        )
        import json

        payload = json.loads(manifest.to_json())
        by_id = {layer["id"]: layer for layer in payload["layers"]}
        self.assertEqual(by_id["l1"]["motion"], "horizontal")
        self.assertEqual(by_id["l1"]["source_direction"], "left")
        self.assertEqual(by_id["l2"]["source_direction"], "top")
        self.assertEqual(by_id["l2"]["motion"], "vertical")
        self.assertEqual(
            by_id["l1"]["bounds"],
            {"x": 10.0, "y": 20.0, "width": 100.0, "height": 80.0},
        )
        # Source-layer visibility is preserved into the manifest (FRD 6/7).
        self.assertTrue(by_id["l1"]["visible"])
        self.assertTrue(by_id["l2"]["visible"])


class TestManifestVisibilityEmission(unittest.TestCase):
    """FRD criteria 6/7: source visibility survives into the manifest."""

    def test_hidden_layer_emits_visible_false(self):
        writer = CapabilitiesScriptingManifestWriter()
        hidden_layer = _make_visual_layer(layer_id="l9", width=100, height=100)
        hidden_layer = dataclasses.replace(
            hidden_layer, is_visible=False, opacity=Opacity(0.0)
        )
        timeline = TimelineEntity(
            actions=[
                TimelineAction(
                    layer_id="l9",
                    start_time=0.0,
                    duration=2.0,
                    reveal_style=RevealStyleVO.BRUSH,
                    motion="horizontal",
                    source_direction="left",
                )
            ]
        )
        manifest = writer.generate_manifest(
            timeline,
            context=ManifestContextVO(
                layer_bounds={"l9": Rect2D(x=0.0, y=0.0, width=100.0, height=100.0)},
                visibility={"l9": hidden_layer.is_visible},
                fps=FrameRate(fps=30.0),
            ),
        )
        import json

        payload = json.loads(manifest.to_json())
        self.assertFalse(payload["layers"][0]["visible"])


if __name__ == "__main__":
    unittest.main()

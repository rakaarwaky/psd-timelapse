"""Unit tests for LayerPipeline capability.

Test IDs: UT-LP-01 to UT-LP-12 from FRD §10.3.1.
"""

import unittest
from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Bounds, ScalarVO
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import Orientation
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import CanvasWidthVO, CanvasHeightVO, RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import ClassificationResult
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    MIN_DURATION,
    MAX_DURATION,
)


def _make_visual_layer(
    layer_id: str = "l1",
    x: float = 0,
    y: float = 0,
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
        bounds=Bounds(x=x, y=y, width=width, height=height),
        opacity=LayerOpacity(1.0 if visible else 0.0),
        visibility=LayerVisibility(is_visible=visible),
        blend_mode="normal",
        content_type=ContentType.CONTENT,
    )


class TestLayerClassification(unittest.TestCase):
    """UT-LP-01 to UT-LP-04: Layer classification tests."""

    def test_ut_lp_01_background_layer(self):
        """UT-LP-01: Lowest z-order layer → NONE reveal style (z-only, no coverage check)."""
        # Small layer, but z=BOTTOM → still classified BACKGROUND by z-order alone.
        layer = _make_visual_layer(
            layer_id="bg",
            width=100,
            height=100,
            z_value=-1,
        )
        result = LayerPipeline.classify_layer(layer)
        self.assertIsInstance(result, ClassificationResult)
        self.assertEqual(result.reveal_style, RevealStyleVO.NONE.value)
        self.assertEqual(result.category, "BACKGROUND")

    def test_ut_lp_02_horizontal_brush(self):
        """UT-LP-02: Horizontally dominant layer (w/h > 2) → BRUSH."""
        layer = _make_visual_layer(width=600, height=100)
        result = LayerPipeline.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH.value)

    def test_ut_lp_02b_horizontal_boundary_2to1(self):
        """UT-LP-02b: Exactly 2:1 (w/h=2.0) is the BRUSH threshold."""
        layer = _make_visual_layer(width=200, height=100)
        result = LayerPipeline.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH.value)

    def test_ut_lp_03_vertical_brush(self):
        """UT-LP-03: Vertically dominant layer (h/w > 2) → BRUSH."""
        layer = _make_visual_layer(width=100, height=600)
        result = LayerPipeline.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH.value)

    def test_ut_lp_03b_vertical_boundary_2to1(self):
        """UT-LP-03b: Exactly 1:2 (h/w=2.0) is the BRUSH threshold."""
        layer = _make_visual_layer(width=100, height=200)
        result = LayerPipeline.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.BRUSH.value)

    def test_ut_lp_04_standard_drag(self):
        """UT-LP-04: Standard layer (within 1:2..2:1) → DRAG."""
        layer = _make_visual_layer(width=180, height=150)  # ratio 1.2
        result = LayerPipeline.classify_layer(layer)
        self.assertEqual(result.reveal_style, RevealStyleVO.DRAG.value)


class TestLayerBatchClassification(unittest.TestCase):
    """Additional: Batch classification tests."""

    def test_classify_layer_batch(self):
        layers = [_make_visual_layer(f"l{i}") for i in range(3)]
        result = LayerPipeline.classify_layer(layers)
        self.assertIsInstance(result, dict)
        self.assertEqual(len(result), 3)

    def test_classify_layer_single(self):
        layer = _make_visual_layer("l1")
        result = LayerPipeline.classify_layer(layer)
        self.assertIsInstance(result, ClassificationResult)


class TestLayerAnalysis(unittest.TestCase):
    """Additional: Layer analysis tests."""

    def test_analyze_layer_visual_layer(self):
        layer = _make_visual_layer(width=200, height=150)
        result = LayerPipeline.analyze_layer(layer, VIDEO_WIDTH, VIDEO_HEIGHT)
        self.assertIsNotNone(result)

    def test_analyze_layer_visual_layer_horizontal(self):
        layer = _make_visual_layer(width=600, height=100)
        result = LayerPipeline.analyze_layer(layer, VIDEO_WIDTH, VIDEO_HEIGHT)
        self.assertEqual(result.orientation, Orientation.HORIZONTAL.value)

    def test_get_orientation_square(self):
        layer = _make_visual_layer(width=100, height=100)
        result = LayerPipeline.get_orientation(layer)
        self.assertEqual(result, Orientation.SQUARE)

    def test_get_orientation_horizontal(self):
        layer = _make_visual_layer(width=200, height=100)
        result = LayerPipeline.get_orientation(layer)
        self.assertEqual(result, Orientation.HORIZONTAL)

    def test_get_orientation_vertical(self):
        layer = _make_visual_layer(width=100, height=200)
        result = LayerPipeline.get_orientation(layer)
        self.assertEqual(result, Orientation.VERTICAL)

    def test_analyze_layer_batch(self):
        layers = [_make_visual_layer(f"l{i}") for i in range(3)]
        result = LayerPipeline.analyze_layer(layers, VIDEO_WIDTH, VIDEO_HEIGHT)
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 3)


class TestComplexity(unittest.TestCase):
    """Additional: Complexity calculation tests."""

    def test_calculate_complexity_small_layer(self):
        layer = _make_visual_layer(width=100, height=100)
        result = LayerPipeline.calculate_complexity(layer)
        self.assertIsInstance(result, ScalarVO)
        self.assertGreater(result.value, 0.0)
        self.assertLessEqual(result.value, 1.0)

    def test_calculate_complexity_large_layer(self):
        layer = _make_visual_layer(width=VIDEO_WIDTH, height=VIDEO_HEIGHT)
        result = LayerPipeline.calculate_complexity(layer)
        self.assertEqual(result.value, 1.0)


class TestDuration(unittest.TestCase):
    """Additional: Duration calculation tests."""

    def test_calculate_duration_small_layer(self):
        layer = _make_visual_layer(width=100, height=100)
        result = LayerPipeline.calculate_duration(layer, CanvasWidthVO(value=VIDEO_WIDTH), CanvasHeightVO(value=VIDEO_HEIGHT))
        self.assertGreaterEqual(result, MIN_DURATION)
        self.assertLessEqual(result, MAX_DURATION)

    def test_calculate_duration_large_layer(self):
        layer = _make_visual_layer(width=VIDEO_WIDTH, height=VIDEO_HEIGHT)
        result = LayerPipeline.calculate_duration(layer, CanvasWidthVO(value=VIDEO_WIDTH), CanvasHeightVO(value=VIDEO_HEIGHT))
        self.assertGreaterEqual(result, MIN_DURATION)
        self.assertLessEqual(result, MAX_DURATION)


class TestHierarchyAnalysis(unittest.TestCase):
    """Additional: Hierarchy analysis tests."""

    def test_analyze_layer_hierarchy_empty(self):
        result = LayerPipeline.analyze_layer_hierarchy([])
        self.assertIsNotNone(result)

    def test_analyze_layer_hierarchy_with_layers(self):
        layers = [
            {"id": "l1", "parent_id": None},
            {"id": "l2", "parent_id": "l1"},
            {"id": "l3", "parent_id": "l1"},
        ]
        result = LayerPipeline.analyze_layer_hierarchy(layers)
        self.assertIsNotNone(result)

    def test_calculate_max_depth(self):
        layers = [
            {"id": "l1", "parent_id": None},
            {"id": "l2", "parent_id": "l1"},
            {"id": "l3", "parent_id": "l2"},
        ]
        result = LayerPipeline._calculate_max_depth(layers)
        self.assertEqual(result.value, 3)


if __name__ == "__main__":
    unittest.main()

"""Unit tests for capabilities_layer_pipeline."""

import pytest

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Opacity
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Bounds
from modules.shared.src.common.taxonomy_base_vo import ZLayer


@pytest.fixture
def layer_800x600():
    return VisualLayer(
        layer_id=LayerId("layer_001"),
        name=LayerName(value="Test Layer"),
        bounds=Bounds(x=0, y=0, width=800, height=600),
        opacity=Opacity(255),
        z_layer=ZLayer(1),
    )


@pytest.fixture
def layer_background():
    return VisualLayer(
        layer_id=LayerId("layer_bg"),
        name=LayerName(value="Background"),
        bounds=Bounds(x=0, y=0, width=1920, height=1080),
        opacity=Opacity(255),
        z_layer=ZLayer(0),
    )


@pytest.fixture
def layer_horizontal():
    return VisualLayer(
        layer_id=LayerId("layer_h"),
        name=LayerName(value="Header"),
        bounds=Bounds(x=0, y=0, width=1920, height=200),
        opacity=Opacity(255),
        z_layer=ZLayer(2),
    )


@pytest.fixture
def layer_vertical():
    return VisualLayer(
        layer_id=LayerId("layer_v"),
        name=LayerName(value="Sidebar"),
        bounds=Bounds(x=0, y=0, width=200, height=1080),
        opacity=Opacity(255),
        z_layer=ZLayer(3),
    )


class TestClassifyLayer:
    def test_background_layer(self, layer_background):
        from modules.scripting.src.capabilities_layer_pipeline import classify_layer

        result = classify_layer(layer_background)
        assert result.category == "BACKGROUND"
        assert result.reveal_style.value == "none"

    def test_horizontal_layer(self, layer_horizontal):
        from modules.scripting.src.capabilities_layer_pipeline import classify_layer

        result = classify_layer(layer_horizontal)
        assert result.reveal_style.value == "brush"

    def test_vertical_layer(self, layer_vertical):
        from modules.scripting.src.capabilities_layer_pipeline import classify_layer

        result = classify_layer(layer_vertical)
        assert result.reveal_style.value == "brush"

    def test_standard_layer(self, layer_800x600):
        from modules.scripting.src.capabilities_layer_pipeline import classify_layer

        result = classify_layer(layer_800x600)
        assert result.reveal_style.value == "drag"
        assert result.direction == "top"


class TestGetDurationForAction:
    def test_drag(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_duration_for_action
        from modules.scripting.src.contract_scripting_protocol import RevealStyle

        assert get_duration_for_action(RevealStyle.DRAG) > 0

    def test_brush(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_duration_for_action
        from modules.scripting.src.contract_scripting_protocol import RevealStyle

        assert get_duration_for_action(RevealStyle.BRUSH) > 0

    def test_fade(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_duration_for_action
        from modules.scripting.src.contract_scripting_protocol import RevealStyle

        assert get_duration_for_action(RevealStyle.FADE) > 0


class TestGetAlternatingActionType:
    def test_even_index(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_alternating_action_type
        from modules.scripting.src.contract_scripting_protocol import RevealStyle

        assert get_alternating_action_type(0) == RevealStyle.BRUSH
        assert get_alternating_action_type(2) == RevealStyle.BRUSH

    def test_odd_index(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_alternating_action_type
        from modules.scripting.src.contract_scripting_protocol import RevealStyle

        assert get_alternating_action_type(1) == RevealStyle.DRAG
        assert get_alternating_action_type(3) == RevealStyle.DRAG


class TestGetPathDirection:
    def test_drag_horizontal(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_path_direction
        from modules.scripting.src.contract_scripting_protocol import Orientation, PathDirection, RevealStyle

        assert get_path_direction(Orientation.HORIZONTAL, RevealStyle.DRAG) == PathDirection.VERTICAL

    def test_drag_vertical(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_path_direction
        from modules.scripting.src.contract_scripting_protocol import Orientation, PathDirection, RevealStyle

        assert get_path_direction(Orientation.VERTICAL, RevealStyle.DRAG) == PathDirection.HORIZONTAL

    def test_brush_horizontal(self):
        from modules.scripting.src.capabilities_layer_pipeline import get_path_direction
        from modules.scripting.src.contract_scripting_protocol import Orientation, PathDirection, RevealStyle

        assert get_path_direction(Orientation.HORIZONTAL, RevealStyle.BRUSH) == PathDirection.HORIZONTAL


class TestCalculateStartTime:
    def test_parallel(self):
        from modules.scripting.src.capabilities_layer_pipeline import calculate_start_time
        from modules.scripting.src.contract_scripting_protocol import SequencingStrategy

        assert calculate_start_time(SequencingStrategy.PARALLEL, 10.0, 2.0) == 2.0

    def test_staggered(self):
        from modules.scripting.src.capabilities_layer_pipeline import calculate_start_time
        from modules.scripting.src.contract_scripting_protocol import SequencingStrategy

        assert calculate_start_time(SequencingStrategy.STAGGERED, 10.0, 2.0) == 10.0

    def test_sequential(self):
        from modules.scripting.src.capabilities_layer_pipeline import calculate_start_time
        from modules.scripting.src.contract_scripting_protocol import SequencingStrategy

        assert calculate_start_time(SequencingStrategy.SEQUENTIAL, 5.0, 1.0) == 5.0

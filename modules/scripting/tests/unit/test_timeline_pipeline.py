"""Unit tests for capabilities_timeline_pipeline."""

import pytest

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Opacity
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Bounds
from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.scripting.src.contract_scripting_protocol import (
    SequencingStrategy,
    TimelineEntity,
)


@pytest.fixture
def simple_layers():
    return [
        VisualLayer(
            layer_id=LayerId(f"layer_{i}"),
            name=LayerName(value=f"Layer {i}"),
            bounds=Bounds(x=0, y=i * 100, width=400, height=300),
            opacity=Opacity(255),
            z_layer=ZLayer(i),
        )
        for i in range(5)
    ]


@pytest.fixture
def single_layer():
    return [
        VisualLayer(
            layer_id=LayerId("layer_0"),
            name=LayerName(value="Single"),
            bounds=Bounds(x=0, y=0, width=800, height=600),
            opacity=Opacity(255),
            z_layer=ZLayer(0),
        )
    ]


class TestCreateTimeline:
    def test_staggered_strategy(self, simple_layers):
        from modules.scripting.src.capabilities_timeline_pipeline import create_timeline

        timeline = create_timeline(simple_layers, strategy=SequencingStrategy.STAGGERED)
        assert isinstance(timeline, TimelineEntity)
        assert len(timeline.actions) == 5

    def test_parallel_strategy(self, simple_layers):
        from modules.scripting.src.capabilities_timeline_pipeline import create_timeline

        timeline = create_timeline(simple_layers, strategy=SequencingStrategy.PARALLEL)
        assert len(timeline.actions) == 5

    def test_empty_layers(self):
        from modules.scripting.src.capabilities_timeline_pipeline import create_timeline

        timeline = create_timeline([])
        assert len(timeline.actions) == 0

    def test_single_layer(self, single_layer):
        from modules.scripting.src.capabilities_timeline_pipeline import create_timeline

        timeline = create_timeline(single_layer)
        assert len(timeline.actions) == 1

    def test_actions_have_positive_duration(self, simple_layers):
        from modules.scripting.src.capabilities_timeline_pipeline import create_timeline

        timeline = create_timeline(simple_layers)
        for action in timeline.actions:
            assert action.duration > 0


class TestPlanTimeline:
    def test_plan_creates_timeline(self, simple_layers):
        from modules.scripting.src.capabilities_timeline_pipeline import plan_timeline
        from modules.scripting.src.capabilities_layer_pipeline import classify_layer

        timeline = plan_timeline(simple_layers, classify_fn=classify_layer)
        assert isinstance(timeline, TimelineEntity)

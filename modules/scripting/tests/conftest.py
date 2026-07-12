"""Shared fixtures for scripting module tests.

Reusable test data for contract, unit, and integration tests.
Import in test files: from conftest import *
"""

import pytest
from typing import List

from modules.shared.src.common.taxonomy_common_vo import (
    LayerId,
    Bounds,
    BlendMode,
    FrameRate,
    Duration,
    ScalarVO,
)
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import (
    LayerName,
    LayerOpacity,
    LayerVisibility,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import (
    Layer,
    Timeline,
    TimelineAction,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    DesignNarrative,
    NarrativePerspective,
    FidelitySimulationMode,
    SimulationMode,
    SequencingStrategy,
)
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassifiedLayer,
    ComplexityScore,
    ComplexityMetrics,
    LayerAnalysis,
    ClassificationResult,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    RevealStyleVO,
    PsdFilePathVO,
    ProjectKeyVO,
    TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
    AlgorithmicTemperament,
    TemperamentStyle,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    DEFAULT_FPS,
)


# ── VisualLayer Fixtures ──


@pytest.fixture
def layer_id() -> LayerId:
    return LayerId("test_layer_01")


@pytest.fixture
def layer_name() -> LayerName:
    return LayerName(value="Test Layer")


@pytest.fixture
def small_bounds() -> Bounds:
    """Small layer (10% canvas area)."""
    return Bounds(x=100, y=100, width=200, height=150)


@pytest.fixture
def medium_bounds() -> Bounds:
    """Medium layer (30% canvas area)."""
    return Bounds(x=50, y=50, width=400, height=300)


@pytest.fixture
def large_bounds() -> Bounds:
    """Large layer (80% canvas area - background)."""
    return Bounds(x=0, y=0, width=900, height=800)


@pytest.fixture
def horizontal_bounds() -> Bounds:
    """Horizontal dominant layer (aspect > 3:1)."""
    return Bounds(x=0, y=100, width=600, height=100)


@pytest.fixture
def vertical_bounds() -> Bounds:
    """Vertical dominant layer (aspect < 1:3)."""
    return Bounds(x=100, y=0, width=100, height=600)


@pytest.fixture
def visual_layer(layer_id, layer_name, small_bounds) -> VisualLayer:
    """Single test VisualLayer."""
    return VisualLayer(
        layer_id=layer_id,
        name=layer_name,
        z_layer=ZLayer.MIDDLE,
        bounds=small_bounds,
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


@pytest.fixture
def background_layer(large_bounds) -> VisualLayer:
    """Background layer (z=0, >80% coverage)."""
    return VisualLayer(
        layer_id=LayerId("bg_layer"),
        name=LayerName(value="Background"),
        z_layer=ZLayer.BOTTOM,
        bounds=large_bounds,
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


@pytest.fixture
def hidden_layer(small_bounds) -> VisualLayer:
    """Hidden/invisible layer."""
    return VisualLayer(
        layer_id=LayerId("hidden_layer"),
        name=LayerName(value="Hidden"),
        z_layer=ZLayer.MIDDLE,
        bounds=small_bounds,
        opacity=LayerOpacity(0.0),
        visibility=LayerVisibility(is_visible=False),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


@pytest.fixture
def horizontal_layer(horizontal_bounds) -> VisualLayer:
    """Horizontal dominant layer."""
    return VisualLayer(
        layer_id=LayerId("horizontal_layer"),
        name=LayerName(value="Horizontal"),
        z_layer=ZLayer.MIDDLE,
        bounds=horizontal_bounds,
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


@pytest.fixture
def vertical_layer(vertical_bounds) -> VisualLayer:
    """Vertical dominant layer."""
    return VisualLayer(
        layer_id=LayerId("vertical_layer"),
        name=LayerName(value="Vertical"),
        z_layer=ZLayer.MIDDLE,
        bounds=vertical_bounds,
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


@pytest.fixture
def five_layers() -> List[VisualLayer]:
    """Five layers with varying sizes for testing."""
    return [
        VisualLayer(
            layer_id=LayerId(f"layer_{i}"),
            name=LayerName(value=f"Layer {i}"),
            z_layer=ZLayer(i - 2),
            bounds=Bounds(x=50 * i, y=50 * i, width=150 + i * 20, height=120 + i * 15),
            opacity=LayerOpacity(1.0),
            visibility=LayerVisibility(),
            blend_mode=BlendMode.NORMAL,
            content_type=ContentType.CONTENT,
        )
        for i in range(5)
    ]


@pytest.fixture
def mixed_layers(five_layers, hidden_layer) -> List[VisualLayer]:
    """Layers with mixed visibility."""
    return five_layers + [hidden_layer]


# ── Layer (shared) Fixtures ──


@pytest.fixture
def shared_layer() -> Layer:
    """Shared Layer object."""
    return Layer(
        id="shared_layer_01",
        name="Shared Layer",
        bounds=Bounds(x=0, y=0, width=100, height=100),
        opacity=1.0,
        visibility=True,
        z_index=0,
    )


@pytest.fixture
def shared_layers() -> List[Layer]:
    """Multiple shared Layer objects."""
    return [
        Layer(id=f"layer_{i}", name=f"Layer {i}", bounds=Bounds(x=0, y=0, width=100, height=100))
        for i in range(3)
    ]


# ── Classification Fixtures ──


@pytest.fixture
def classification_result_brush() -> ClassificationResult:
    return ClassificationResult(
        category="BRUSH",
        reveal_style="brush",
        reason="Horizontal texture",
        direction="left",
    )


@pytest.fixture
def classification_result_drag() -> ClassificationResult:
    return ClassificationResult(
        category="DRAG",
        reveal_style="drag",
        reason="Standard element",
        direction="top",
    )


@pytest.fixture
def classification_result_none() -> ClassificationResult:
    return ClassificationResult(
        category="BACKGROUND",
        reveal_style="none",
        reason="Background layer",
    )


@pytest.fixture
def classified_layer(shared_layer, classification_result_drag) -> ClassifiedLayer:
    return ClassifiedLayer(
        layer=shared_layer,
        category="DRAG",
        complexity=ComplexityScore(value=0.5),
    )


@pytest.fixture
def classified_layers() -> List[ClassifiedLayer]:
    return [
        ClassifiedLayer(
            layer=Layer(id=f"layer_{i}", name=f"Layer {i}", bounds=Bounds(x=0, y=0, width=100, height=100)),
            category="brush" if i % 2 == 0 else "drag",
            complexity=ComplexityScore(value=0.3 + i * 0.1),
        )
        for i in range(5)
    ]


# ── Narrative Fixtures ──


@pytest.fixture
def empty_narrative() -> DesignNarrative:
    return DesignNarrative(title="Empty", layer_count=0)


@pytest.fixture
def simple_narrative() -> DesignNarrative:
    return DesignNarrative(
        title="Simple Project",
        arc="BUILDUP",
        layer_count=5,
        total_duration=20.0,
        total_duration_seconds=20.0,
        temperament_style="methodical",
        perspective=NarrativePerspective.WIDE,
        mode=FidelitySimulationMode.BALANCED,
        simulation_mode=SimulationMode.METHODICAL_CONSTRUCTION,
        acts=[{"name": "Act 1", "layers": "3"}, {"name": "Act 2", "layers": "2"}],
        chapter_count=2,
        focus_points=["layer_1", "layer_2"],
        beats=["intro:establishing", "climax:peak"],
        tags=["test"],
    )


@pytest.fixture
def climax_narrative() -> DesignNarrative:
    return DesignNarrative(
        title="Climax Project",
        arc="CLIMAX",
        layer_count=10,
        total_duration=45.0,
        total_duration_seconds=45.0,
        temperament_style="confident",
    )


# ── Temperament Fixtures ──


@pytest.fixture
def methodical_temperament() -> AlgorithmicTemperament:
    return AlgorithmicTemperament.defaults()[TemperamentStyle.METHODICAL]


@pytest.fixture
def confident_temperament() -> AlgorithmicTemperament:
    return AlgorithmicTemperament.defaults()[TemperamentStyle.CONFIDENT]


@pytest.fixture
def default_temperament() -> AlgorithmicTemperament:
    return AlgorithmicTemperament()


# ── Timeline Fixtures ──


@pytest.fixture
def empty_timeline() -> Timeline:
    return Timeline(fps=DEFAULT_FPS, actions=[])


@pytest.fixture
def simple_timeline() -> Timeline:
    return Timeline(
        fps=DEFAULT_FPS,
        actions=[
            TimelineAction(layer_id="l1", start_time=1.5, duration=2.5, reveal_style="brush"),
            TimelineAction(layer_id="l2", start_time=4.5, duration=3.0, reveal_style="drag"),
        ],
    )


@pytest.fixture
def three_action_timeline() -> Timeline:
    return Timeline(
        fps=DEFAULT_FPS,
        actions=[
            TimelineAction(layer_id="l1", start_time=1.5, duration=2.5, reveal_style="brush"),
            TimelineAction(layer_id="l2", start_time=4.5, duration=3.0, reveal_style="drag"),
            TimelineAction(layer_id="l3", start_time=8.0, duration=2.0, reveal_style="fade"),
        ],
    )


# ── Config Fixtures ──


@pytest.fixture
def default_config() -> TimelineConfigVO:
    return TimelineConfigVO()


@pytest.fixture
def custom_config() -> TimelineConfigVO:
    return TimelineConfigVO(
        fps=30.0,
        sequencing="PARALLEL",
        max_duration_seconds=120.0,
    )


@pytest.fixture
def psd_file_path() -> PsdFilePathVO:
    return PsdFilePathVO(value="/tmp/test.psd")


@pytest.fixture
def project_key() -> ProjectKeyVO:
    return ProjectKeyVO(value="PSDTL")


# ── Validation Fixtures ──


@pytest.fixture
def valid_psd_spec() -> dict:
    return {"has_minimum_layers": True, "layer_count": 5}


@pytest.fixture
def invalid_psd_spec() -> dict:
    return {"has_minimum_layers": False, "layer_count": 0}


@pytest.fixture
def valid_constraints() -> dict:
    return {"min_layers": 1}


@pytest.fixture
def strict_constraints() -> dict:
    return {"min_layers": 10}


@pytest.fixture
def passing_validation_rule():
    from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
        ValidationRule,
        RuleIdVO,
        ConditionVO,
        ErrorMessageVO,
        SeverityVO,
    )
    return ValidationRule(
        rule_id=RuleIdVO("RULE_01"),
        condition=ConditionVO("always_true"),
        error_message=ErrorMessageVO("Should not fail"),
        severity=SeverityVO("ERROR"),
    )

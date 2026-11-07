"""Shared fixtures for scripting benchmark suite."""

from collections.abc import Callable

import pytest

from modules.shared.src.common.taxonomy_common_vo import Bounds, Opacity, Rect2D
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    CLIP_MASK_DURATION_SECONDS,
    DRAG_DURATION,
)
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    RevealStyleVO,
    TimelineAction,
    ZLayer,
)

# Deterministic display-name variants that exercise every branch of
# CapabilitiesLayerClassifier.classify_layer without touching psd-tools.
_CLASSIFY_NAMES = (
    "Background",
    "right-side",
    "left-side",
    "vertical tall",
    "horizontal wide",
    "diagonal art",
    "center element",
    "square logo",
)


def _make_layer(name: str, z_layer: ZLayer = ZLayer.MIDDLE) -> LayerVO:
    """Build one deterministic LayerVO used across benchmarks."""
    return LayerVO(
        layer_id=LayerId(f"layer_{name}"),
        name=name,
        bounds=Bounds(x=10.0, y=20.0, width=480, height=270, angle_degrees=0.0),
        opacity=Opacity(1.0),
        z_layer=z_layer,
    )


@pytest.fixture
def classify_layers() -> list[LayerVO]:
    """A representative mix of layers covering every classification path."""
    return [_make_layer(name) for name in _CLASSIFY_NAMES]


@pytest.fixture
def timeline() -> TimelineEntity:
    """A timeline with one action per RevealStyle plus a static layer."""
    actions = [
        TimelineAction(
            layer_id="layer_brush",
            start_time=0.0,
            duration=BRUSH_DURATION,
            reveal_style=RevealStyleVO.BRUSH,
            motion="vertical",
            source_direction="top",
            clip_duration=CLIP_MASK_DURATION_SECONDS,
        ),
        TimelineAction(
            layer_id="layer_drag",
            start_time=BRUSH_DURATION + CLIP_MASK_DURATION_SECONDS,
            duration=DRAG_DURATION,
            reveal_style=RevealStyleVO.DRAG,
            motion="vertical",
            source_direction="bottom",
            clip_duration=CLIP_MASK_DURATION_SECONDS,
        ),
    ]
    return TimelineEntity(frame_rate=30.0, actions=actions)


@pytest.fixture
def layer_bounds() -> dict[str, Rect2D]:
    """Bounds keyed by action layer id for manifest generation."""
    return {
        "layer_brush": Rect2D(x=10.0, y=20.0, width=480, height=270),
        "layer_drag": Rect2D(x=60.0, y=80.0, width=320, height=640),
    }


@pytest.fixture
def build_manifest(
    timeline: TimelineEntity, layer_bounds: dict[str, Rect2D]
) -> Callable[[], object]:
    """Return a zero-IO callable that builds a scripting manifest in memory."""
    from modules.scripting.src.capabilities_scripting_manifest_writer import (
        CapabilitiesScriptingManifestWriter,
    )

    writer = CapabilitiesScriptingManifestWriter()

    def _build() -> object:
        return writer.generate_manifest(timeline, layer_bounds)

    return _build

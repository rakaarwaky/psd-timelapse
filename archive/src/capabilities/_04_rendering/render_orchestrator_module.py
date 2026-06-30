"""
Module: render_orchestrator_module.py

Tujuan:
    Multiple pipeline stages → Orchestrated execution

Masalah:
    Pipeline stages (composition, encoding, output) must execute in correct dependency order

Solusi:
    Orchestrates pipeline stages with dependency resolution and parallel execution where safe
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    FrameOutputPort,
    RenderOrchestratorConfig,
    UIRendererPort,
)

from src.core._02_capabilities._04_rendering._04_pipelines.full_pipeline_renderer import (
    FullPipelineRenderer,
)
from src.core._02_capabilities._04_rendering._04_pipelines.layer_sequence_renderer import (
    LayerSequenceRenderer,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._04_rendering.rendering_protocol import (
        CompositorProtocol as FrameCompositor,
        LayerEntity,
        WorldEntity,
    )


def _RenderOrchestrator____init__(
    self,
    config: RenderOrchestratorConfig,
    ui_renderer: UIRendererPort | None = None,
    exr_output: FrameOutputPort | None = None,
    video_output: FrameOutputPort | None = None,
):
    self.config = config
    self.ui_renderer = ui_renderer
    self.exr_output = exr_output
    self.video_output = video_output
    self._layer_renderer = LayerSequenceRenderer(config, exr_output, video_output)
    self._full_renderer = FullPipelineRenderer(config, ui_renderer)


def _RenderOrchestrator__render_layer_sequence(
    self,
    layer: LayerEntity,
    get_layer_image: Callable[..., Any],
    timeline_info: dict[str, Any],
) -> dict[str, Any]:
    """
    Render a single layer's animation sequence.

    Orchestrates:
    1. iterate_layer_states yields FrameData (pure)
    2. FrameOutputPort writes to disk (I/O)

    Returns:
        Manifest dict with layer render info
    """
    return self._layer_renderer.render(layer, get_layer_image, timeline_info)


def _RenderOrchestrator__render_full_pipeline(
    self,
    world: WorldEntity,
    timeline: Any,
    compositor: FrameCompositor,
    find_layer_fn: Callable[..., Any],
    progress_callback: Callable[[int, int], None] | None = None,
) -> Iterator[tuple[int, Any]]:
    """
    Full 4-pass render pipeline.

    Pass 1: UI Render (static shell)
    Pass 2: Layout Transform
    Pass 3: Layer Animation States
    Pass 4: Compositing

    Yields:
        (frame_number, composited_image)
    """
    return self._full_renderer.render(
        world, timeline, compositor, find_layer_fn, progress_callback
    )


def RenderOrchestrator(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RenderOrchestrator`."""
    _obj = SimpleNamespace(_capability_name="RenderOrchestrator")
    setattr(
        _obj,
        "render_layer_sequence",
        MethodType(_RenderOrchestrator__render_layer_sequence, _obj),
    )
    setattr(
        _obj,
        "render_full_pipeline",
        MethodType(_RenderOrchestrator__render_full_pipeline, _obj),
    )
    _RenderOrchestrator____init__(_obj, *args, **kwargs)
    return _obj


def create_render_orchestrator(  # type: ignore[no-untyped-def]
    config: RenderOrchestratorConfig | None = None, **kwargs
) -> RenderOrchestrator:
    """Factory function for RenderOrchestrator."""
    return RenderOrchestrator(config or RenderOrchestratorConfig(**kwargs))

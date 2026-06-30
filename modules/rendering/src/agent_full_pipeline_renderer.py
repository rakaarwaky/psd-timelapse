"""
Module: full_pipeline_renderer.py

Tujuan:
    Timeline → Complete MP4 output through full pipeline

Masalah:
    End-to-end rendering requires coordinating all pipeline stages in sequence

Solusi:
    Runs the complete pipeline: pre-flight → frame production → composition → encoding → finalization
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

from collections.abc import Callable, Iterator
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._04_rendering._04_pipelines.pipeline_manager_module import (
    PipelineManager,
)

from ..rendering_protocol import CompositeConfig

if TYPE_CHECKING:
    # Import from protocol directly (avoid circular import)
    from src.core._02_capabilities._04_rendering.rendering_protocol import (
        CompositorProtocol,
        RenderOrchestratorConfig,
        UIRendererPort,
        WorldEntity,
    )


def _FullPipelineRenderer____init__(
    self, config: RenderOrchestratorConfig, ui_renderer: UIRendererPort | None
):
    self.config = config
    self.ui_renderer = ui_renderer


def _FullPipelineRenderer__render(
    self,
    world: WorldEntity,
    timeline: Any,
    compositor: CompositorProtocol,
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
    total_frames = int(timeline.total_duration * self.config.fps)
    static_ui = None
    if self.ui_renderer:
        layers_data = [
            {"name": layer.name, "visible": layer.visible, "id": layer.id}
            for layer in world.scene.calculate_iterate_all()
        ]
        static_ui = self.ui_renderer.render_static_ui(layers_data)
    pipeline_manager = PipelineManager(
        CompositeConfig(width=1080, height=1920, fps=self.config.fps)
    )
    for frame_num in range(total_frames):
        psd_content = compositor.compose_psd_content({}, find_layer_fn)
        if static_ui:
            final_frame = pipeline_manager.compose_frame(static_ui, psd_content)
        else:
            final_frame = psd_content
        if progress_callback and frame_num % 30 == 0:
            progress_callback(frame_num, total_frames)
        yield (frame_num, final_frame)


def FullPipelineRenderer(*args, **kwargs):
    """Factory compatibility wrapper replacing class `FullPipelineRenderer`."""
    _obj = SimpleNamespace(_capability_name="FullPipelineRenderer")
    setattr(_obj, "render", MethodType(_FullPipelineRenderer__render, _obj))
    _FullPipelineRenderer____init__(_obj, *args, **kwargs)
    return _obj

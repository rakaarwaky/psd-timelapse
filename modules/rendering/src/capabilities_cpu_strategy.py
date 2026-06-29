"""
Module: cpu_strategy_module.py

Tujuan:
    Frame data → CPU-rendered output

Masalah:
    CPU rendering is always available but slower; needs optimization for large frames

Solusi:
    CPU rendering strategy using NumPy/Pillow for pure-software frame processing
"""

from __future__ import annotations

from collections.abc import Callable
from types import MethodType, SimpleNamespace
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    RenderContext,
    WorldEntity,
)
from src.infrastructure._03_external._01_render.Adapter_Pillow_Backend import (
    CpuBackendAdapter,
)

# Factory type aliases (blind)
AnimControllerFactory = Callable[[int, int], Any]
CompositorFactory = Callable[[Any, Any], Any]

if TYPE_CHECKING:
    pass


def _CPURenderStrategy____init__(self, world: WorldEntity):
    self.world = world


def _CPURenderStrategy__execute(
    self,
    context: RenderContext,
    anim_controller_factory: AnimControllerFactory | None = None,
    compositor_factory: CompositorFactory | None = None,
    execution_fn: Callable | None = None,
    backend: Any | None = None,
    cursor_overlay_adapter: Any | None = None,
    layer_compositor_adapter: Any | None = None,
) -> str:
    # Setup pipeline with backend from kwargs
    if backend is None:
        backend = CpuBackendAdapter()
    # The following line seems to be incomplete or malformed in the instruction.
    # Assuming `pipeline_cfg` is defined elsewhere or this is a placeholder.
    # Also, removing the trailing single quote from the instruction.
    # pipeline = PipelineManager(pipeline_cfg, backend=backend)
    if execution_fn is None:
        raise RuntimeError(
            "execution_fn must be injected into CPURenderStrategy (Hexagonal Boundary)"
        )
    return execution_fn(
        world=self.world,
        config=context.config,
        timeline=context.timeline,
        video_port=context.video_port,
        ui_renderer=context.ui_renderer,
        find_layer_fn=context.find_layer_fn,
        progress_callback=context.emit_fn,
        camera=context.camera,
        media_output=context.media_output,
        anim_controller_factory=anim_controller_factory,
        compositor_factory=compositor_factory,
        backend=backend,
        cursor_overlay_adapter=cursor_overlay_adapter,
        layer_compositor_adapter=layer_compositor_adapter,
    )


def CPURenderStrategy(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CPURenderStrategy`."""
    _obj = SimpleNamespace(_capability_name="CPURenderStrategy")
    setattr(_obj, "execute", MethodType(_CPURenderStrategy__execute, _obj))
    _CPURenderStrategy____init__(_obj, *args, **kwargs)
    return _obj

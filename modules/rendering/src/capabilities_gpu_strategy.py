"""
Module: gpu_strategy_module.py

Tujuan:
    Frame data → GPU-accelerated rendered output

Masalah:
    GPU rendering is faster but not always available; needs graceful degradation

Solusi:
    GPU rendering strategy with hardware detection and automatic CPU fallback
"""

from __future__ import annotations

from collections.abc import Callable
from types import MethodType, SimpleNamespace
from typing import Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CompositorPort,
    GpuRendererPort,
    RenderContext,
    WorldEntity,
)
from src.infrastructure._03_external._01_render.Adapter_Pillow_Backend import (
    CpuBackendAdapter,
)

# Factory type aliases (blind)
AnimControllerFactory = Callable[[int, int], Any]
CompositorFactory = Callable[[Any, Any], Any]


def _GPURenderStrategy____init__(self, world: WorldEntity):
    self.world = world
    self.gpu_port: GpuRendererPort | None = None
    self.ui_renderer_factory: Callable[[], Any] | None = None
    self.compositor_port: CompositorPort | None = None
    self.backend: Any = None


def _GPURenderStrategy__initialize(
    self,
    gpu_port: GpuRendererPort,
    ui_renderer_factory: Callable[[], Any],
    compositor: CompositorPort | None = None,
    backend: Any = None,
    cursor_overlay_adapter: Any = None,
    layer_compositor_adapter: Any = None,
) -> None:
    self.gpu_port = gpu_port
    self.ui_renderer_factory = ui_renderer_factory
    self.compositor_port = compositor
    self.backend = backend
    self.cursor_overlay_adapter = cursor_overlay_adapter
    self.layer_compositor_adapter = layer_compositor_adapter


def _GPURenderStrategy__execute(
    self,
    context: RenderContext,
    anim_controller_factory: AnimControllerFactory | None = None,
    compositor_factory: CompositorFactory | None = None,
    execution_fn: Callable | None = None,
    **kwargs: Any,
) -> str:
    if execution_fn is None:
        raise RuntimeError(
            "execution_fn must be injected into GPURenderStrategy (Hexagonal Boundary)"
        )

    backend_to_use = self.backend if self.backend is not None else CpuBackendAdapter()

    return execution_fn(
        world=self.world,
        config=context.config,
        timeline=context.timeline,
        video_port=context.video_port,
        ui_renderer=context.ui_renderer,
        find_layer_fn=context.find_layer_fn,
        progress_callback=context.emit_fn,
        camera=context.camera,
        gpu_port=self.gpu_port,
        backend=backend_to_use,
        compositor_port=self.compositor_port,
        anim_controller_factory=anim_controller_factory,
        compositor_factory=compositor_factory,
        cursor_overlay_adapter=self.cursor_overlay_adapter,
        layer_compositor_adapter=self.layer_compositor_adapter,
        media_output=context.media_output,
    )


def GPURenderStrategy(*args, **kwargs):
    """Factory compatibility wrapper replacing class `GPURenderStrategy`."""
    _obj = SimpleNamespace(_capability_name="GPURenderStrategy")
    setattr(_obj, "initialize", MethodType(_GPURenderStrategy__initialize, _obj))
    setattr(_obj, "execute", MethodType(_GPURenderStrategy__execute, _obj))
    _GPURenderStrategy____init__(_obj, *args, **kwargs)
    return _obj

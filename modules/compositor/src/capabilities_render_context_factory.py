"""
Module: render_context_factory.py

Tujuan:
    Config → RenderContext with all pipeline dependencies

Masalah:
    Render context needs to aggregate config, ports, and state into one injectable object

Solusi:
    Factory that builds a complete RenderContext from configuration and port implementations
"""

from types import MethodType, SimpleNamespace

from collections.abc import Callable
from typing import Any

from ..contract_rendering_protocol import CameraEntity
from ..contract_rendering_protocol import LayerEntity
from ..contract_rendering_protocol import TimelineEntity
from ..contract_rendering_protocol import (
    WorldEntity,
)
from ..contract_rendering_protocol import VideoPort
from ..contract_rendering_protocol import RenderConfig
from ..contract_rendering_protocol import RenderContext
from ..contract_rendering_protocol import MediaOutputPath


def _RenderContextFactory____init__(
    self,
    timeline: TimelineEntity | None,
    video_port: VideoPort | None,
    ui_renderer_factory: Callable[[], Any] | None,
    camera: CameraEntity,
    media_path: MediaOutputPath | None,
    animator_factory: Callable[[int, int], Any] | None,
    compositor_factory: Callable[[Any, Any], Any] | None,
    world: WorldEntity | None,
    emit_fn: Callable,
):
    self.timeline = timeline
    self.video_port = video_port
    self.ui_renderer_factory = ui_renderer_factory
    self.camera = camera
    self.media_path = media_path
    self.animator_factory = animator_factory
    self.compositor_factory = compositor_factory
    self.world = world
    self.emit_fn = emit_fn


def _RenderContextFactory__create(self, config: RenderConfig) -> RenderContext:
    if not all([self.timeline, self.video_port, self.ui_renderer_factory]):
        raise RuntimeError("Components missing")
    if self.ui_renderer_factory is None:
        raise RuntimeError("UI Renderer Factory is missing")
    return RenderContext(
        config=config,
        timeline=self.timeline,
        video_port=self.video_port,
        ui_renderer=self.ui_renderer_factory(),
        find_layer_fn=self._find_layer,
        emit_fn=self.emit_fn,
        camera=self.camera,
        media_output=self.media_path,
        animator_factory=self.animator_factory,
        compositor_factory=self.compositor_factory,
    )


def _RenderContextFactory___find_layer(self, layer_id: str) -> LayerEntity | None:
    if not self.world:
        return None
    for layer in self.world.scene.calculate_iterate_visible():
        if layer.id == layer_id:
            return layer
    return None


def RenderContextFactory(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RenderContextFactory`."""
    _obj = SimpleNamespace(_capability_name="RenderContextFactory")
    setattr(_obj, "create", MethodType(_RenderContextFactory__create, _obj))
    setattr(_obj, "_find_layer", MethodType(_RenderContextFactory___find_layer, _obj))
    _RenderContextFactory____init__(_obj, *args, **kwargs)
    return _obj

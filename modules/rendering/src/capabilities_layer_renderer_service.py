"""
Module: layer_renderer_service_module.py

Tujuan:
    Layer config → Layer rendering service

Masalah:
    Layer rendering needs a service wrapper for dependency injection

Solusi:
    Service module that wraps layer rendering logic with injectable dependencies
"""

from types import MethodType, SimpleNamespace

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

# Import from protocol directly (avoid circular import)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerEntity,
    LayerRenderConfig,
)

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerManifest,
    RenderManifest,
)

from src.core._02_capabilities._04_rendering._07_services.layer_animation_service_module import (
    create_layer_animation_service,
)
from src.core._02_capabilities._04_rendering._07_services.layer_renderer_logic import (
    render_layer_logic,
)

if TYPE_CHECKING:
    FrameOutputPort = Any


def _LayerRenderer____init__(
    self,
    config: LayerRenderConfig,
    exr_port: Optional["FrameOutputPort"] = None,
    video_port: Optional["FrameOutputPort"] = None,
):
    self.config = config
    self.manifests: list[LayerManifest] = []
    self.exr_port = exr_port
    self.video_port = video_port
    self.service = create_layer_animation_service(config)


def _LayerRenderer__render_layer(
    self,
    layer: LayerEntity,
    get_layer_image: Callable[[LayerEntity], Any],
    timeline_info: dict[str, Any],
) -> LayerManifest:
    """
    Render a single layer using pure state generator and injected ports.
    """
    manifest = render_layer_logic(
        self.config,
        self.service,
        layer,
        get_layer_image,
        timeline_info,
        self.exr_port,
        self.video_port,
    )
    self.manifests.append(manifest)
    return manifest


def _LayerRenderer__get_render_manifest(self) -> RenderManifest:
    """Get complete render manifest."""
    total_frames = max((m.total_frames for m in self.manifests), default=0)
    return RenderManifest(
        total_frames=total_frames,
        fps=self.config.fps,
        canvas_size=(self.config.canvas_width, self.config.canvas_height),
        layers=self.manifests,
    )


def LayerRenderer(*args, **kwargs):
    """Factory compatibility wrapper replacing class `LayerRenderer`."""
    _obj = SimpleNamespace(_capability_name="LayerRenderer")
    setattr(_obj, "render_layer", MethodType(_LayerRenderer__render_layer, _obj))
    setattr(
        _obj,
        "get_render_manifest",
        MethodType(_LayerRenderer__get_render_manifest, _obj),
    )
    _LayerRenderer____init__(_obj, *args, **kwargs)
    return _obj


def create_layer_renderer(
    config: LayerRenderConfig,
    exr_port: Optional["FrameOutputPort"] = None,
    video_port: Optional["FrameOutputPort"] = None,
) -> LayerRenderer:
    """
    Factory function for LayerRenderer.
    Ports MUST be injected manually.
    """
    return LayerRenderer(config, exr_port=exr_port, video_port=video_port)

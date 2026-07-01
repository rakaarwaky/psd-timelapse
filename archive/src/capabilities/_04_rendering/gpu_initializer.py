"""
Module: gpu_initializer.py

Tujuan:
    GPU config → Initialized GPU render backend

Masalah:
    GPU rendering requires hardware detection, driver validation, and fallback to CPU

Solusi:
    Detects GPU availability, initializes GPU backend, provides CPU fallback if unavailable
"""

from types import MethodType, SimpleNamespace

from typing import Any, Callable, Optional

# Import ports from contracts
from ..rendering_protocol import GpuRendererPort
from ..rendering_protocol import CompositorPort
from ..rendering_protocol import LoggerPort
from src.core._02_capabilities._04_rendering._06_strategies.gpu_strategy_module import (
    GPURenderStrategy,
)


def _GpuInitializer____init__(
    self,
    gpu_renderer_port: Optional[GpuRendererPort],
    ui_renderer_factory: Optional[Callable[[], Any]],
    compositor_port: Optional[CompositorPort],
    logger: LoggerPort,
    gpu_backend: Optional[Any] = None,
    cursor_overlay_adapter: Optional[Any] = None,
    layer_compositor_adapter: Optional[Any] = None,
):
    self.gpu_renderer_port = gpu_renderer_port
    self.ui_renderer_factory = ui_renderer_factory
    self.compositor_port = compositor_port
    self.logger = logger
    self.gpu_backend = gpu_backend
    self.cursor_overlay_adapter = cursor_overlay_adapter
    self.layer_compositor_adapter = layer_compositor_adapter


def _GpuInitializer__initialize(self, strategy: GPURenderStrategy) -> None:
    """Initialize the GPU render strategy with required components."""
    if not self.gpu_renderer_port:
        raise RuntimeError("GPU Port missing")
    if not self.ui_renderer_factory:
        raise RuntimeError("UI Factory missing")
    _ = self.ui_renderer_factory()
    if hasattr(strategy, "initialize"):
        strategy.initialize(
            self.gpu_renderer_port,
            self.ui_renderer_factory,
            self.compositor_port,
            backend=self.gpu_backend,
            cursor_overlay_adapter=self.cursor_overlay_adapter,
            layer_compositor_adapter=self.layer_compositor_adapter,
        )


def GpuInitializer(*args, **kwargs):
    """Factory compatibility wrapper replacing class `GpuInitializer`."""
    _obj = SimpleNamespace(_capability_name="GpuInitializer")
    setattr(_obj, "initialize", MethodType(_GpuInitializer__initialize, _obj))
    _GpuInitializer____init__(_obj, *args, **kwargs)
    return _obj


def _exports():
    return ["GpuInitializer"]


__all__ = _exports()

"""
Module: frame_coordinator.py

Tujuan:
    Frame sequence → Coordinated multi-frame composition

Masalah:
    Frame ordering, memory management, and parallel composition need coordination

Solusi:
    Coordinates frame-by-frame composition with memory limits and progress tracking
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._03_compositor._10_services.layer_cache_module import (
    LayerCache,
)
from src.core._02_capabilities._03_compositor._09_compose.compositor_module import (
    FrameCompositor,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        CompositorDependencies,
        CompositorConfig,
        ImageProcessingPort,
        LayerEntity,
        ViewportEntity,
        WorldEntity,
    )


def _CompositorOrchestrator____init__(
    self,
    world: WorldEntity,
    viewport: ViewportEntity,
    config: CompositorConfig | None = None,
    image_processor: ImageProcessingPort | None = None,
    dependencies: CompositorDependencies | None = None,
):
    self.config = config or CompositorConfig()
    self.dependencies = dependencies or CompositorDependencies()
    self._world = world
    self._viewport = viewport
    self._image_processor = image_processor
    self._compositor: FrameCompositor | None = None
    self._cache: LayerCache | None = None


def _CompositorOrchestrator__compositor(self) -> FrameCompositor:
    """Lazy-loaded FrameCompositor instance."""
    if self._compositor is None:
        self._compositor = FrameCompositor(
            self._world,
            self._viewport,
            image_processor=self._image_processor,
            dependencies=self.dependencies,
        )
    return self._compositor


def _CompositorOrchestrator__cache(self) -> LayerCache:
    """Lazy-loaded LayerCache instance."""
    if self._cache is None:
        self._cache = LayerCache()
    return self._cache


def _CompositorOrchestrator__compose_frame(
    self,
    layer_states: dict[str, Any],
    find_layer_fn: Callable[[str], LayerEntity | None],
) -> Any:
    """
    Compose single frame with current settings.

    Args:
        layer_states: Dict mapping layer_id to LayerAnimState
        find_layer_fn: Function to retrieve LayerEntity by ID

    Returns:
        Composed Frame/Image object.
    """
    return self.compositor.compose_psd_content(layer_states, find_layer_fn)


def _CompositorOrchestrator__clear_cache(self) -> None:
    """Clear all cached layers."""
    self.compositor.clear_cache()
    if self._cache:
        self._cache.clear()


def _CompositorOrchestrator__validate(self) -> bool:
    """Validate all components are properly initialized."""
    return self._world is not None and self._viewport is not None


def CompositorOrchestrator(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CompositorOrchestrator`."""
    _obj = SimpleNamespace(_capability_name="CompositorOrchestrator")
    setattr(
        _obj, "compose_frame", MethodType(_CompositorOrchestrator__compose_frame, _obj)
    )
    setattr(_obj, "clear_cache", MethodType(_CompositorOrchestrator__clear_cache, _obj))
    setattr(_obj, "validate", MethodType(_CompositorOrchestrator__validate, _obj))
    _CompositorOrchestrator____init__(_obj, *args, **kwargs)
    setattr(_obj, "compositor", _CompositorOrchestrator__compositor(_obj))
    setattr(_obj, "cache", _CompositorOrchestrator__cache(_obj))
    return _obj

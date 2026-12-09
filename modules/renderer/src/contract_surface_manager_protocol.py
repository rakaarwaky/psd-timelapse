"""Surface manager protocol for texture resolution and caching."""

from abc import ABC, abstractmethod

from PIL import Image

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
)
from modules.renderer.src.taxonomy_renderer_vo import SurfaceHandleVO


class ISurfaceManagerProtocol(ABC):
    """Contract for texture/surface allocation, lookup, and LRU caching."""

    @abstractmethod
    def resolve_layer_image(self, layer: SceneLayer) -> Image.Image:
        """Resolve one layer into RGBA pixels from inline data, cache, or path.

        The returned image is READ-ONLY for every caller: it may be the shared
        cache instance, so mutating it or its buffers corrupts later frames.
        """

    @abstractmethod
    def surface_handle(self, layer: SceneLayer) -> SurfaceHandleVO:
        """Return the cached surface identity for one layer."""

    @abstractmethod
    def release(self) -> None:
        """Evict every cached surface and release backend resources."""


__all__ = ["ISurfaceManagerProtocol"]

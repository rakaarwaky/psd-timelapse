"""Surface manager capability for texture resolution and LRU caching."""

from collections import OrderedDict

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneLayer
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    SurfaceManagerProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    SurfaceHandleVO,
    lru_lookup,
    lru_store,
    resolve_layer_pixels,
)


class CapabilitiesSurfaceManager(SurfaceManagerProtocol):
    """Resolve layer textures into pixels with an LRU surface cache."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, cache_limit: int = TEXTURE_STORE_LIMIT) -> None:
        self._cache_limit = cache_limit
        self._pixel_cache: OrderedDict[str, Image.Image] = OrderedDict()

    # ─── Block 2: Protocol ABC Method Implementation ──────────
    def resolve_layer_image(self, layer: SceneLayer) -> Image.Image:
        """Resolve one layer into RGBA pixels from inline data, cache, or path."""
        key = self._cache_key(layer)
        if key is not None:
            cached = lru_lookup(self._pixel_cache, key)
            if cached is not None:
                return cached.copy()
        resolved = resolve_layer_pixels(layer)
        if key is not None:
            lru_store(self._pixel_cache, key, resolved, self._cache_limit)
        return resolved.copy()

    def surface_handle(self, layer: SceneLayer) -> SurfaceHandleVO:
        """Return the cached surface identity for one layer."""
        image = resolve_layer_pixels(layer)
        return SurfaceHandleVO(
            key=self._cache_key(layer) or layer.layer_id,
            width=image.width,
            height=image.height,
            cached=self._cache_key(layer) in self._pixel_cache,
        )

    def release(self) -> None:
        """Evict every cached surface."""
        self._pixel_cache.clear()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    @staticmethod
    def _cache_key(layer: SceneLayer) -> str | None:
        """Build the dedupe key from embedded image data or the texture path."""
        if layer.image_data is not None:
            return f"{layer.layer_id}_{id(layer.image_data)}"
        if layer.texture_path:
            return f"{layer.layer_id}_{layer.texture_path}"
        return None

    def __repr__(self) -> str:
        return (
            f"CapabilitiesSurfaceManager(entries={len(self._pixel_cache)}, "
            f"limit={self._cache_limit})"
        )


__all__ = ["CapabilitiesSurfaceManager"]

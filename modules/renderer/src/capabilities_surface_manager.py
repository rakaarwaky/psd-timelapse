"""Surface manager capability for texture resolution and LRU caching."""

import logging
from collections import OrderedDict

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneLayer
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    SurfaceManagerProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_constant import (
    MAX_TEXTURE_PIXELS,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    SurfaceHandleVO,
    blank_texture,
    lru_lookup,
    lru_store,
    resolve_layer_pixels,
    surface_cache_key,
)

_LOGGER = logging.getLogger(__name__)

# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesSurfaceManager(SurfaceManagerProtocol):
    """Resolve layer textures into pixels with an LRU surface cache."""

    def __init__(self, cache_limit: int = TEXTURE_STORE_LIMIT) -> None:
        self._cache_limit = cache_limit
        self._pixel_cache: OrderedDict[str, Image.Image] = OrderedDict()

    # ─── Block 2: Protocol ABC Method Implementation ──────────
    def resolve_layer_image(self, layer: SceneLayer) -> Image.Image:
        """Resolve one layer into RGBA pixels from inline data, cache, or path.

        The returned image is READ-ONLY shared cache state: a cache hit hands
        back the very same object every time, so callers must not mutate it or
        any buffer taken from it. Decode failures and oversized textures
        degrade to the blank placeholder and are never cached.
        """
        key = self._cache_key(layer)
        if key is not None:
            cached = lru_lookup(self._pixel_cache, key)
            if cached is not None:
                return cached
        try:
            resolved = resolve_layer_pixels(layer)
        except (OSError, ValueError):
            _LOGGER.warning(
                "texture decode failed for layer=%s", layer.layer_id, exc_info=True
            )
            return blank_texture()
        if resolved.width * resolved.height > MAX_TEXTURE_PIXELS:
            _LOGGER.warning(
                "texture rejected oversized layer=%s (%dx%d)",
                layer.layer_id,
                resolved.width,
                resolved.height,
            )
            return blank_texture()
        if key is not None:
            lru_store(self._pixel_cache, key, resolved, self._cache_limit)
        return resolved

    def surface_handle(self, layer: SceneLayer) -> SurfaceHandleVO:
        """Return the cached surface identity for one layer."""
        key = self._cache_key(layer)
        image = self.resolve_layer_image(layer)
        return SurfaceHandleVO(
            key=key or layer.layer_id,
            width=image.width,
            height=image.height,
            cached=key is not None and key in self._pixel_cache,
        )

    def release(self) -> None:
        """Evict every cached surface."""
        self._pixel_cache.clear()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    @staticmethod
    def _cache_key(layer: SceneLayer) -> str | None:
        """Build the dedupe key from embedded image data or the texture path."""
        return surface_cache_key(layer)

    def __repr__(self) -> str:
        return (
            f"CapabilitiesSurfaceManager(entries={len(self._pixel_cache)}, "
            f"limit={self._cache_limit})"
        )

__all__ = ["CapabilitiesSurfaceManager"]

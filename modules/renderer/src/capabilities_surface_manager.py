"""Surface manager capability for texture resolution and LRU caching."""

import logging
from collections import OrderedDict
from typing import Final

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
    TEXTURE_STORE_MAX_BYTES,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneLayer,
    lru_store_bounded,
    raster_bytes,
)
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    ISurfaceManagerProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_constant import (
    MAX_TEXTURE_PIXELS,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    SurfaceHandleVO,
    blank_texture,
    lru_lookup,
    resolve_layer_pixels,
    surface_cache_key,
)

_LOGGER: Final = logging.getLogger(__name__)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesSurfaceManager(ISurfaceManagerProtocol):
    """Resolve layer textures into pixels with an LRU surface cache.

    The cache is one owner of decoded RGBA planes, so it is bounded twice on
    every insert: by ``cache_limit`` entries and by
    ``TEXTURE_STORE_MAX_BYTES``, the ceiling it shares with the compositor
    texture store rather than a second number for the same payload.
    """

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
        oversized = self._oversized_source(layer)
        if oversized is not None:
            _LOGGER.warning(
                "texture rejected oversized layer=%s (%dx%d)",
                layer.layer_id,
                oversized[0],
                oversized[1],
            )
            return blank_texture()
        try:
            resolved = resolve_layer_pixels(layer)
        except (OSError, ValueError, Image.DecompressionBombError):
            _LOGGER.warning(
                "texture decode failed for layer=%s", layer.layer_id, exc_info=True
            )
            return blank_texture()
        if key is not None:
            lru_store_bounded(
                self._pixel_cache,
                key,
                resolved,
                self._cache_limit,
                TEXTURE_STORE_MAX_BYTES,
                raster_bytes,
            )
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

    @staticmethod
    def _probe_header(path: str) -> tuple[int, int] | None:
        """Read one texture's declared size without decoding its pixels.

        Returns None when the header cannot be read; the decode path below
        then reports the failure with the full traceback.
        """
        try:
            probe = Image.open(path)
        except (OSError, ValueError, Image.DecompressionBombError):
            return None
        try:
            return probe.size
        finally:
            probe.close()

    @classmethod
    def _oversized_source(cls, layer: SceneLayer) -> tuple[int, int] | None:
        """Return the first source beyond the pixel budget, header-only.

        The budget must fire before PIL materializes a decode bomb's pixels:
        an inline image carries its size without decoding, a file is probed
        through Image.open's header read, and the mask joins the check because
        apply_mask_and_opacity would decode it too.
        """
        inline = getattr(layer, "image_data", None)
        if isinstance(inline, Image.Image):
            sizes: list[tuple[int, int]] = [inline.size]
        elif layer.texture_path:
            probed = cls._probe_header(layer.texture_path)
            if probed is None:
                return None
            sizes = [probed]
        else:
            return None
        if layer.mask_texture_path:
            mask_size = cls._probe_header(layer.mask_texture_path)
            if mask_size is not None:
                sizes.append(mask_size)
        for width, height in sizes:
            if width * height > MAX_TEXTURE_PIXELS:
                return (width, height)
        return None

    def __repr__(self) -> str:
        return (
            f"CapabilitiesSurfaceManager(entries={len(self._pixel_cache)}, "
            f"limit={self._cache_limit})"
        )


__all__ = ["CapabilitiesSurfaceManager"]

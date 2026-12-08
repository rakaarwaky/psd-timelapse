"""In-memory texture registry for compositor-generated scene planes."""

from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from PIL import Image

from modules.shared.src.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
    TEXTURE_STORE_MAX_BYTES,
)
from modules.shared.src.taxonomy_compositor_vo import (
    RasterLike,
    SceneLayer,
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
)

# AES404-exception: process-global texture store. Bounded at TEXTURE_STORE_MAX_BYTES
# (128 MiB) and TEXTURE_STORE_LIMIT entries. Shared across containers by design;
# per-container ownership tracked in BACKLOG COMP-06 / ARCHITECTURE.md § 12.
_texture_store: OrderedDict[str, Image.Image] = OrderedDict()


def _entry_bytes(raster: RasterLike) -> int:
    """Price one stored entry, counting an unmeasurable payload as zero bytes.

    ``raster_bytes`` reads the ``RasterLike`` surface (a two-field ``size`` plus
    ``getbands``). A payload that does not carry it - a foreign object a consumer
    left in this process-global store - makes the arithmetic fail instead of
    reporting a size, and one entry nobody can price must not stall eviction of
    the planes that share the budget with it. Such a value is therefore priced at
    zero bytes and still leaves the store through the entry-count limit.
    """
    size = getattr(raster, "size", None)
    bands = getattr(raster, "getbands", None)
    if not (isinstance(size, tuple) and len(size) == 2 and callable(bands)):
        return 0
    return raster_bytes(raster)


def store_texture(path_str: str, image: object) -> None:
    """Register one rendered frame texture under its virtual path."""
    if isinstance(image, Image.Image):
        lru_store_bounded(
            _texture_store,
            str(path_str),
            image,
            TEXTURE_STORE_LIMIT,
            TEXTURE_STORE_MAX_BYTES,
            _entry_bytes,
        )


def peek_texture(path_str: str) -> Image.Image | None:
    """Return a stored texture copy, or None when absent."""
    image = lru_lookup(_texture_store, str(path_str))
    if image is not None:
        return image.copy()
    return None


def with_inline_pixels(layers: Sequence[SceneLayer]) -> list[SceneLayer]:
    """Attach registry pixels inline so scene frames are self-contained.

    A layer whose texture was evicted from the in-memory store (large renders
    exceed ``TEXTURE_STORE_LIMIT``/``TEXTURE_STORE_MAX_BYTES``) falls back to
    re-reading its PNG from ``texture_path`` on disk.
    """
    resolved: list[SceneLayer] = []
    for layer in layers:
        if layer.image_data is None and layer.texture_path:
            pixels = peek_texture(layer.texture_path)
            if pixels is None:
                try:
                    pixels = Image.open(Path(layer.texture_path)).convert("RGBA")
                except OSError:
                    pixels = None
            if pixels is not None:
                resolved.append(replace(layer, image_data=pixels))
                continue
        resolved.append(layer)
    return resolved

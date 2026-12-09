"""In-memory texture registry for compositor-generated scene planes."""

import threading
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from PIL import Image

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    RasterLike,
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
    TEXTURE_STORE_MAX_BYTES,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
)

# AES404-exception: process-global texture store. Bounded at TEXTURE_STORE_MAX_BYTES
# (128 MiB) and TEXTURE_STORE_LIMIT entries. Shared across containers by design;
# per-container ownership tracked in BACKLOG COMP-06 / ARCHITECTURE.md § 12.
_texture_store: OrderedDict[str, Image.Image] = OrderedDict()

# The store and its incremental byte accounting are process-global, so two
# containers inserting (or reading while another inserts) concurrently must not
# interleave lru_store_bounded's pop/insert/evict sequence or its running
# total. One lock serialises every registry mutation and lookup; reads copy
# or hand out the reference AFTER releasing it, so a slow pixel copy never
# blocks another container's insert.
_store_lock = threading.Lock()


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
        with _store_lock:
            lru_store_bounded(
                _texture_store,
                path_str,
                image,
                TEXTURE_STORE_LIMIT,
                TEXTURE_STORE_MAX_BYTES,
                _entry_bytes,
            )


def peek_texture(path_str: str) -> Image.Image | None:
    """Return a stored texture COPY, or None when absent.

    The copy is an owned, mutable buffer for callers that need one. Frame-path
    consumers that only read the pixels should use :func:`peek_texture_shared`
    instead — copying every hit re-allocated the full decoded image per plane
    per frame for buffers nothing ever mutates.
    """
    with _store_lock:
        image = lru_lookup(_texture_store, path_str)
    if image is not None:
        return image.copy()
    return None


def peek_texture_shared(path_str: str) -> Image.Image | None:
    """Return the store's own texture for READ-ONLY frame consumers, or None.

    Ownership contract: the returned image is shared registry state (and may
    also be pinned by a scene frame, the reveal cache, or a PNG on disk), so a
    consumer must treat it — and any buffer taken from it — as read-only and
    copy before any in-place operation. The renderer honours that contract:
    ``resolve_layer_pixels`` copies at its mutation boundary before mask and
    opacity compositing, and the surface manager already documents its cache
    hits as read-only shared state. Eviction or replacement under this
    reference never mutates the pixels it hands out — a later store simply
    swaps the dict entry while existing frames keep the image they hold.
    """
    with _store_lock:
        return lru_lookup(_texture_store, path_str)


def with_inline_pixels(layers: Sequence[SceneLayer]) -> list[SceneLayer]:
    """Attach registry pixels inline so scene frames are self-contained.

    A layer whose texture was evicted from the in-memory store (large renders
    exceed ``TEXTURE_STORE_LIMIT``/``TEXTURE_STORE_MAX_BYTES``) falls back to
    re-reading its PNG from ``texture_path`` on disk. Registered planes are
    attached by reference (``peek_texture_shared``): the pixels are immutable
    shared state, so every retained neighbour frame in the renderer's
    motion-blur window points at one buffer instead of a per-frame copy.
    """
    resolved: list[SceneLayer] = []
    for layer in layers:
        if layer.image_data is None and layer.texture_path:
            pixels = peek_texture_shared(layer.texture_path)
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

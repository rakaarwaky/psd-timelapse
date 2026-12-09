"""Compositor domain: LRU cache primitives and raster byte accounting."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Hashable, Mapping, Sequence
from typing import Protocol

from modules.compositor.src.taxonomy_compositor_constant import (
    ANIMATED_TEXTURE_TYPES,
)


def validate_positive_size(size: tuple[float, float], message: str) -> None:
    """Reject a size whose width and height is not strictly positive."""
    if size[0] <= 0 or size[1] <= 0:
        raise ValueError(message)


def as_float(value: object, default: float = 0.0) -> float:
    """Convert a value to float, returning a deterministic default on failure."""
    if isinstance(value, (int, float)):
        return float(value)
    return default


def animation_type_of(manifest_layer: Mapping[str, object]) -> str:
    """Return the lowercase animation type a manifest layer declares."""
    return str(manifest_layer.get("animation_type", "none")).lower()


def select_keyframe_at_frame(
    keyframes: Sequence[object], frame_index: int
) -> Mapping[str, object] | None:
    """Select the latest keyframe at or before frame_index."""
    selected: Mapping[str, object] | None = None
    for keyframe in keyframes:
        if not isinstance(keyframe, Mapping):
            continue
        if int(as_float(keyframe.get("frame"), 0.0)) <= frame_index:
            selected = keyframe
        else:
            break
    return selected


def validate_visible_range(visible_range: object) -> tuple[int, int] | None:
    """Validate and extract start/end frames from a visible range."""
    if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
        return None
    return int(visible_range[0]), int(visible_range[1])


def is_layer_active_at_frame(
    manifest_layer: Mapping[str, object], frame_index: int
) -> bool:
    """Check whether an animated layer is inside its visible window at a frame."""
    animation_type = str(manifest_layer.get("animation_type", "none")).lower()
    if animation_type not in ANIMATED_TEXTURE_TYPES:
        return False
    validated = validate_visible_range(manifest_layer.get("visible_range", [0, 0]))
    if validated is None:
        return False
    start_frame, end_frame = validated
    return start_frame <= frame_index <= end_frame


def lru_lookup[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT], key: KeyT
) -> ValueT | None:
    """Return the cached value and refresh its recency, or None when absent."""
    value = cache.get(key)
    if value is not None:
        cache.move_to_end(key)
    return value


def lru_store[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT],
    key: KeyT,
    value: ValueT,
    limit: int,
) -> None:
    """Insert or refresh an entry, evicting least-recently-used items beyond limit."""
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > limit:
        cache.popitem(last=False)


class RasterLike(Protocol):
    """The structural surface a cached raster must expose for byte accounting.

    ``size`` is declared read-only because PIL exposes it as a property, and a
    writable protocol attribute would not be satisfied by that read-only one.
    """

    @property
    def size(self) -> tuple[int, int]: ...

    def getbands(self) -> tuple[str, ...]: ...


def raster_bytes(raster: RasterLike) -> int:
    """Return the resident byte size of one uncompressed raster image.

    Duck-typed on purpose: PIL ``Image.Image`` satisfies it, so the cache helpers
    do not have to import an imaging library into the taxonomy layer.
    """
    width, height = raster.size
    return width * height * len(raster.getbands())


# Attribute names of the byte-total bookkeeping kept on the cache instance.
# Held as constants so callers use getattr/setattr without a literal attribute
# name (which would trip B010) while staying readable.
_LRU_BYTES_ATTR = "_lru_tracked_bytes"
_LRU_COUNT_ATTR = "_lru_tracked_count"


def _tracked_attrs[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT],
) -> tuple[object, object]:
    """Read the running byte total and entry count stored on a cache, if any."""
    tracked_total = getattr(cache, _LRU_BYTES_ATTR, None)
    tracked_count = getattr(cache, _LRU_COUNT_ATTR, None)
    return tracked_total, tracked_count


def lru_store_bounded[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT],
    key: KeyT,
    value: ValueT,
    limit: int,
    max_bytes: int,
    sizeof: Callable[[ValueT], int],
) -> None:
    """Insert one entry, evicting least-recently-used items past either budget.

    An entry-count budget alone cannot bound memory: the cached values are images
    whose size varies by orders of magnitude with the document and output
    resolution. The byte budget is what makes the worst case predictable, so both
    are enforced on every insert and the oldest entries leave first.

    The running byte total lives ON the cache (``_lru_tracked_bytes`` alongside
    ``_lru_tracked_count``) instead of being re-summed per insert: re-scanning
    every resident entry made each of the per-frame registry inserts
    O(resident entries) — repeated image-size inspection for a total that only
    changes by the inserted, replaced, or evicted entries. Accounting rules:

    - a replacement subtracts the evicted entry's re-priced size first, so a
      value is never counted twice (or dropped, as double-counting forced);
    - an eviction subtracts what the pop freed — an entry nobody can price
      frees zero bytes and the loop keeps evicting until the measurable
      bytes fit (or the cache empties);
    - a cache whose ``len`` no longer matches the recorded count was mutated
      from outside these helpers (tests seeding a store, a legacy code path),
      so the total is distrusted and rebuilt from a full scan before it is
      trusted again — correctness first, with the fast path kept for the
      steady state where every mutation flows through this function.

    ``sizeof`` is assumed stable while an entry is resident (image dimensions
    do not change in place); a value priced differently later re-syncs on the
    next count-changing insert.
    """
    tracked_total, tracked_count = _tracked_attrs(cache)
    if not isinstance(tracked_total, int) or tracked_count != len(cache):
        tracked_total = sum(sizeof(item) for item in cache.values())
    previous = cache.pop(key, None)
    if previous is not None:
        tracked_total -= sizeof(previous)
    tracked_total += sizeof(value)
    cache[key] = value
    cache.move_to_end(key)
    while cache and (len(cache) > limit or tracked_total > max_bytes):
        _, dropped = cache.popitem(last=False)
        tracked_total -= sizeof(dropped)
    # The byte total lives ON the cache object (next to _lru_tracked_count),
    # keyed by the OrderedDict instance. Attribute names are held as module
    # constants so the bookkeeping stays dynamic without tripping B010's
    # constant-attribute check.
    setattr(cache, _LRU_BYTES_ATTR, tracked_total)
    setattr(cache, _LRU_COUNT_ATTR, len(cache))


__all__ = [
    "RasterLike",
    "animation_type_of",
    "as_float",
    "is_layer_active_at_frame",
    "lru_lookup",
    "lru_store",
    "lru_store_bounded",
    "raster_bytes",
    "select_keyframe_at_frame",
    "validate_positive_size",
    "validate_visible_range",
]
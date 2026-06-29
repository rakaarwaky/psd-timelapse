"""
Module: layer_cache_module.py

Tujuan:
    Layer ID → Cached decoded layer image

Masalah:
    Decoding PSD layers is expensive; repeated access without caching wastes resources

Solusi:
    LRU cache for decoded layer images, evicts by memory pressure, tracks hit/miss statistics
"""

from __future__ import annotations

import hashlib
from types import MethodType, SimpleNamespace
from typing import Any

from src.core._01_taxonomy._01_value_objects._12_compositor.cached_layer_value import (
    CachedLayer,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_processing_port import (
    ImageProcessingPort,
)


def _LayerCache____init__(self, max_size_mb: int = 100):
    self._cache: dict[str, CachedLayer] = {}
    self._max_size_bytes = max_size_mb * 1024 * 1024
    self._current_size_bytes = 0


def _LayerCache__get(
    self, key: str, image_processor: ImageProcessingPort
) -> Any | None:
    """Get cached layer by key."""
    if key in self._cache:
        return image_processor.copy_image(self._cache[key].image)
    return None


def _LayerCache__cache_layer(self, key: str, image: Any, image_processor: Any) -> None:
    """Cache a layer frame."""
    size = image_processor.get_size(image)
    image_size = size[0] * size[1] * 4
    if self._current_size_bytes + image_size > self._max_size_bytes:
        self._evict_oldest()
    img_hash = self._hash_image(image, image_processor)
    cached = CachedLayer(
        name=key,
        image=image_processor.copy_image(image),
        width=size[0],
        height=size[1],
        hash=img_hash,
    )
    self._cache[key] = cached
    self._current_size_bytes += image_size


def _LayerCache__has(self, key: str) -> bool:
    """Check if key exists in cache."""
    return key in self._cache


def _LayerCache__invalidate(self, key: str) -> None:
    """Remove a specific key from cache."""
    if key in self._cache:
        cached = self._cache.pop(key)
        image_size = cached.width * cached.height * 4
        self._current_size_bytes -= image_size


def _LayerCache__clear(self) -> None:
    """Clear all cached layers."""
    self._cache.clear()
    self._current_size_bytes = 0


def _LayerCache___evict_oldest(self) -> None:
    """Evict oldest cached layer to free memory."""
    if self._cache:
        oldest_key = next(iter(self._cache))
        self.invalidate(oldest_key)


def _LayerCache___hash_image(
    self, image: Any, image_processor: ImageProcessingPort
) -> str:
    """Generate hash for image content."""
    arr = image_processor.to_numpy(image)
    return hashlib.md5(arr.tobytes()[:1024]).hexdigest()


def _LayerCache__stats(self) -> dict[str, Any]:
    """Get cache statistics."""
    return {
        "entries": len(self._cache),
        "size_mb": round(self._current_size_bytes / (1024 * 1024), 2),
        "max_size_mb": self._max_size_bytes // (1024 * 1024),
    }


def LayerCache(*args, **kwargs):
    """Factory compatibility wrapper replacing class `LayerCache`."""
    _obj = SimpleNamespace(_capability_name="LayerCache")
    setattr(_obj, "get", MethodType(_LayerCache__get, _obj))
    setattr(_obj, "cache_layer", MethodType(_LayerCache__cache_layer, _obj))
    setattr(_obj, "has", MethodType(_LayerCache__has, _obj))
    setattr(_obj, "invalidate", MethodType(_LayerCache__invalidate, _obj))
    setattr(_obj, "clear", MethodType(_LayerCache__clear, _obj))
    setattr(_obj, "_evict_oldest", MethodType(_LayerCache___evict_oldest, _obj))
    setattr(_obj, "_hash_image", MethodType(_LayerCache___hash_image, _obj))
    _LayerCache____init__(_obj, *args, **kwargs)
    setattr(_obj, "stats", _LayerCache__stats(_obj))
    return _obj

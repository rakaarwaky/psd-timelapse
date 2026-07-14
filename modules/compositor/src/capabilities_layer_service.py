"""
Module: layer_service.py

Tujuan:
    Layer entity → Prepared layer image ready for composition

Masalah:
    Layers need decoding, resizing, and format conversion before compositing

Solusi:
    Service that decodes, transforms, and prepares layer images for the composition pipeline
"""

from __future__ import annotations

from typing import Any

from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerEntity


class LayerRetrievalService:
    """Decode, transform, and cache layer images for the composition pipeline."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._layer_cache: dict[Any, Any] = {}

    def get_layer_image(self, layer: LayerEntity) -> Any | None:
        cache_key = layer.id
        cached = self._layer_cache.get(cache_key)
        if cached is None:
            cached = self._layer_cache.get(str(cache_key))
        if cached is not None:
            return getattr(cached, "image", cached)
        image_data = getattr(layer, "image_data", None)
        if image_data is None:
            metadata = getattr(layer, "metadata", None)
            if isinstance(metadata, dict):
                image_data = metadata.get("image_data")
        if image_data is not None:
            w = int(layer.bounds.width) if hasattr(layer.bounds, "width") else 0
            h = int(layer.bounds.height) if hasattr(layer.bounds, "height") else 0
            cached_layer = {
                "name": layer.name,
                "image": image_data,
                "width": w,
                "height": h,
                "hash": str(layer.id),
            }
            self._layer_cache[layer.id] = cached_layer
            self._layer_cache[str(layer.id)] = cached_layer
            return image_data
        return None

    def clear_cache(self) -> None:
        self._layer_cache.clear()

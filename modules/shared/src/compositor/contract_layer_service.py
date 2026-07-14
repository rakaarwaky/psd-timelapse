"""
Module: contract_layer_service.py

Tujuan:
    Contract (port) + canonical implementation for layer image retrieval/caching
    used across compositor capabilities.

Masalah:
    Capability files need LayerRetrievalService but must not import it from a
    peer capability module (AES201). The interface AND its canonical impl live
    here in the contract layer; capability modules re-export it.

Solusi:
    Declare LayerRetrievalProtocol (the abstraction) and LayerRetrievalService
    (the canonical implementation). Capabilities depend on the protocol;
    instantiation sites use the contract-layer impl. No capability->capability
    and no circular import (contract does not import capability modules).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerEntity


class LayerRetrievalProtocol(ABC):
    """Abstraction for retrieving prepared layer images for composition."""

    @abstractmethod
    def get_layer_image(self, layer: LayerEntity) -> object | None:
        ...

    @abstractmethod
    def clear_cache(self) -> None:
        ...


class LayerRetrievalService(LayerRetrievalProtocol):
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


__all__ = ["LayerRetrievalProtocol", "LayerRetrievalService"]

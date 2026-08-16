"""
Purpose: Contract (port) + canonical implementation for layer image retrieval/caching used across compositor capabilities.
"""

from abc import ABC, abstractmethod
from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerEntity


class LayerRetrievalProtocol(ABC):
    """Abstraction for retrieving prepared layer images for composition."""

    @abstractmethod
    def get_layer_image(self, layer: LayerEntity) -> object | None:
        ...

    @abstractmethod
    def clear_cache(self) -> None:
        ...


__all__ = ["LayerRetrievalProtocol"]

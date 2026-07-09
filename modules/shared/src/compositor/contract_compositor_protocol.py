# PURPOSE: Agent-level protocol for compositor orchestrator

from typing import Protocol, runtime_checkable
from abc import abstractmethod

from ..common.taxonomy_common_constant import ResultBox, BlendMode


@runtime_checkable
class Compositor(Protocol):
    """
    Role: The Visual Assembler
    Responsibility: Combines layers, applies blend modes, manages
    visual hierarchy, and produces the final composite image.
    """

    @abstractmethod
    def composite_layers(self, layer_ids: list[str]) -> ResultBox:
        """Merge multiple layers into a single composite."""
        ...

    @abstractmethod
    def set_blend_mode(self, layer_id: str, mode: BlendMode) -> ResultBox:
        """Apply a blend mode to a specific layer."""
        ...

    @abstractmethod
    def reorder_layer(self, layer_id: str, new_index: int) -> ResultBox:
        """Move a layer to a new position in the stack."""
        ...

    @abstractmethod
    def flatten(self) -> ResultBox:
        """Flatten all visible layers into a single output."""
        ...


__all__ = ["Compositor", "CachedLayer", "CompositeFrame"]

CompositorAgent = Compositor
__all__.append("CompositorAgent")

# PURPOSE: Agent-level protocol for compositor orchestrator


from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import BlendMode, LayerCollectionVO, LayerId, ResultBox, ScalarVO


class Compositor(ABC):
    """
    Role: The Visual Assembler
    Responsibility: Combines layers, applies blend modes, manages
    visual hierarchy, and produces the final composite image.
    """

    @abstractmethod
    def composite_layers(self, layer_ids: LayerCollectionVO) -> ResultBox:
        """Merge multiple layers into a single composite."""
        ...

    @abstractmethod
    def set_blend_mode(self, layer_id: LayerId, mode: BlendMode) -> ResultBox:
        """Apply a blend mode to a specific layer."""
        ...

    @abstractmethod
    def reorder_layer(self, layer_id: LayerId, new_index: ScalarVO) -> ResultBox:
        """Move a layer to a new position in the stack."""
        ...

    @abstractmethod
    def flatten(self) -> ResultBox:
        """Flatten all visible layers into a single output."""
        ...


__all__ = ["Compositor", "CompositorAgent"]

CompositorAgent = Compositor

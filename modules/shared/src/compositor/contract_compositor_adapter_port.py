# PURPOSE: Compositor-specific infrastructure adapter ports

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import MessageVO
from ..common.contract_adapter_port import (
    CompositorPort,
    CursorOverlayPort,
    ImageProcessingPort,
    LayerCompositorPort,
    UIRendererPort,
)


class CompositorAdapterPort(ABC):
    """Marker base class for compositor infrastructure adapters.

    All compositor-side adapter ports are defined once in
    ``common/contract_adapter_port.py`` and re-exported here to give
    consumers a stable, feature-scoped import path. Implementations
    should inherit from the specific port class they satisfy.
    """

    @abstractmethod
    def adapter_layer(self) -> MessageVO:
        """Return the adapter layer identifier (always 'compositor')."""
        ...


__all__ = [
    "CompositorAdapterPort",
    "CompositorPort",
    "CursorOverlayPort",
    "ImageProcessingPort",
    "LayerCompositorPort",
    "UIRendererPort",
]

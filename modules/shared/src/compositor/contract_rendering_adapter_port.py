# PURPOSE: Rendering-specific infrastructure adapter ports

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import MessageVO
from ..common.contract_adapter_port import (
    ArrayMathPort,
    ExrExportPort,
    GpuRendererPort,
    ImageLibraryPort,
)


class RenderingAdapterPort(ABC):
    """Marker base class for rendering infrastructure adapters.

    All rendering-side adapter ports are defined once in
    ``common/contract_adapter_port.py`` and re-exported here to give
    consumers a stable, feature-scoped import path. Implementations
    should inherit from the specific port class they satisfy.
    """

    @abstractmethod
    def adapter_layer(self) -> MessageVO:
        """Return the adapter layer identifier (always 'rendering')."""
        ...


__all__ = [
    "ArrayMathPort",
    "ExrExportPort",
    "GpuRendererPort",
    "ImageLibraryPort",
    "RenderingAdapterPort",
]

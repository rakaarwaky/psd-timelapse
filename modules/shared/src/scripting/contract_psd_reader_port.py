from abc import ABC, abstractmethod
# PURPOSE: PSD reader port — outbound interface for reading PSD files.



from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from ..common.taxonomy_common_vo import LayerCollectionVO
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    PsdInfoVO,
)


class PsdInputPort(ABC):
    """Port for reading PSD files into the scripting domain."""

    @abstractmethod
    def load_psd(self, _file_path: PsdFilePathVO) -> LayerCollectionVO:
        """Load PSD layers from a file path."""
        ...

    @abstractmethod
    def get_psd_info(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Get metadata about a PSD file without full parsing."""
        ...


class PsdReaderPort(ABC):
    """Port for reading PSD file handles."""

    @abstractmethod
    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        """Open a PSD file and return its root layer."""
        ...

    @abstractmethod
    def get_layers(self, _handle: VisualLayer) -> LayerCollectionVO:
        """Extract layer info from a PSD handle."""
        ...

    @abstractmethod
    def extract_layer_image(self, _layer_handle: VisualLayer) -> PsdInfoVO:
        """Extract image data from a layer handle."""
        ...

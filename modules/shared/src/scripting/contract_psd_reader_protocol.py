from abc import ABC, abstractmethod
# PURPOSE: PSD reader port — outbound interface for reading PSD files.

from collections.abc import MutableMapping, Sequence
from typing import Optional

import numpy as np

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import BlendMode
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    BlendModeKeyVO,
    PsdFilePathVO,
    PsdInfoVO,
)
from modules.shared.src.scripting.taxonomy_scripting_layer_vo import PsdLayerDataVO


class PsdInputPort(ABC):
    """Port for reading PSD files into the scripting domain."""

    @abstractmethod
    def load_psd(self, _file_path: PsdFilePathVO) -> Sequence[PsdLayerDataVO]:
        """Load PSD layers from a file path."""
        ...

    @abstractmethod
    def get_psd_info(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Get metadata about a PSD file without full parsing."""
        ...

    @abstractmethod
    def validate_psd(self, file_path: PsdFilePathVO) -> bool:
        """Validate that a PSD file exists and is readable."""
        ...

    @abstractmethod
    def load(self, file_path: PsdFilePathVO) -> object:
        """Load a PSD file and return a world entity."""
        ...

    @abstractmethod
    def get_blend_mode(self, blend_mode_key: BlendModeKeyVO) -> BlendMode:
        """Resolve a PSD blend mode key to a domain BlendMode enum."""
        ...

    @abstractmethod
    def health_check(self) -> bool:
        """Check if the PSD reader dependency is available."""
        ...

    @abstractmethod
    def load_psd_for_input(self, file_path: PsdFilePathVO) -> Sequence[VisualLayer]:
        """Load PSD and return layers as VisualLayer entities."""
        ...


class PsdReaderPort(ABC):
    """Port for reading PSD file handles."""

    @abstractmethod
    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        """Open a PSD file and return its root layer."""
        ...

    @abstractmethod
    def get_layers(self, _handle: VisualLayer) -> Sequence[VisualLayer]:
        """Extract layer info from a PSD handle."""
        ...

    @abstractmethod
    def extract_layer_image(
        self,
        file_path: PsdFilePathVO | str,
        layer_id: str,
        apply_effects: bool = True,
    ) -> Optional[np.ndarray]:
        """Extract image data from a specific layer as a numpy array."""
        ...

    @abstractmethod
    def extract_all_layer_images(
        self,
        file_path: PsdFilePathVO | str,
        apply_effects: bool = True,
    ) -> MutableMapping[str, Optional[np.ndarray]]:
        """Extract image data from all layers as numpy arrays."""
        ...

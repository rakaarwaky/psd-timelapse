from abc import ABC, abstractmethod
from collections.abc import Sequence

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO, PsdInfoVO


class PsdInputPort(ABC):
    """Contract for the PSD operations required by the active Scripting agent."""

    @abstractmethod
    def validate_psd(self, file_path: PsdFilePathVO) -> bool:
        """Validate that one PSD path exists and is readable."""
        ...

    @abstractmethod
    def get_psd_info(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Return dimensions and layer count for one PSD."""
        ...

    @abstractmethod
    def load_psd_for_input(self, file_path: PsdFilePathVO) -> Sequence[VisualLayer]:
        """Load ordered top-level layers for the active pipeline."""
        ...

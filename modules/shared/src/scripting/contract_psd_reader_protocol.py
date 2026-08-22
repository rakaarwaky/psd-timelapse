from abc import ABC, abstractmethod
from collections.abc import Sequence

from modules.shared.src.common.taxonomy_layer_vo import LayerVO
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.scripting.taxonomy_scripting_vo import PsdInfoVO


class PsdInputProtocol(ABC):
    """Protocol for the PSD operations required by the active Scripting agent."""

    @abstractmethod
    def validate_psd(self, file_path: PsdFilePathVO) -> None:
        """Validate one PSD path and raise an actionable error on failure."""
        ...

    @abstractmethod
    def get_psd_info(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Return dimensions and layer count for one PSD."""
        ...

    @abstractmethod
    def load_psd_for_input(self, file_path: PsdFilePathVO) -> Sequence[LayerVO]:
        """Load ordered top-level layers for the active pipeline."""
        ...

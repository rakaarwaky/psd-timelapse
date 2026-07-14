# PURPOSE: Protocol for timeline pipeline capabilities.
# Abstracts the timeline planning and sequencing methods.

from abc import ABC, abstractmethod
from collections.abc import Sequence

from modules.shared.src.common.taxonomy_common_vo import Duration
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    Orientation,
    PathDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    RevealStyleVO,
    LayerCountVO,
    SequenceIndexVO,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    SequencingStrategy,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
)


class TimelinePipelineProtocol(ABC):
    """Protocol for timeline pipeline capabilities.

    Classes that handle timeline planning and sequencing must
    implement this protocol.
    """

    @staticmethod
    @abstractmethod
    def get_duration_for_action(action_type: RevealStyleVO) -> Duration:
        """Return the configured duration for a given reveal action type."""
        ...

    @staticmethod
    @abstractmethod
    def get_alternating_action_type(index: SequenceIndexVO) -> RevealStyleVO:
        """Return alternating BRUSH/DRAG based on layer index parity."""
        ...

    @staticmethod
    @abstractmethod
    def get_path_direction(
        orientation: Orientation, action_type: RevealStyleVO
    ) -> PathDirection:
        """Determine the path direction from orientation and action type."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_start_time(
        strategy: SequencingStrategy, current_time: Duration, intro_duration: Duration
    ) -> Duration:
        """Calculate animation start time based on sequencing strategy."""
        ...

    @staticmethod
    @abstractmethod
    def sort_layers_by_z_index(layers: Sequence[LayerEntity]) -> Sequence[LayerEntity]:
        """Sort layers by their z-index value."""
        ...

    @staticmethod
    @abstractmethod
    def estimate_duration(layer_count: LayerCountVO, strategy: SequencingStrategy) -> Duration:
        """Estimate total duration for a given layer count and strategy."""
        ...

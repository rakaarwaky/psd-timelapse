# PURPOSE: Protocol for layer pipeline helpers (classify, duration, path direction).
# Abstracts the static helper methods shared across capabilities that work with layers.
# TimelinePipeline and any other capability that needs these helpers must import
# this protocol — NOT the concrete LayerPipeline implementation.

from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import ClassificationResult
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    Orientation,
    PathDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_vo import SequencingStrategy


class LayerPipelineProtocol(ABC):
    """Protocol for layer pipeline static helpers.

    Capabilities that need layer classification or duration helpers must
    depend on this abstraction rather than importing LayerPipeline directly.
    """

    @staticmethod
    @abstractmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult:
        """Classify a single layer and return a ClassificationResult."""
        ...

    @staticmethod
    @abstractmethod
    def get_duration_for_action(action_type: RevealStyleVO) -> float:
        """Return the configured duration for a given reveal action type."""
        ...

    @staticmethod
    @abstractmethod
    def get_alternating_action_type(index: int) -> RevealStyleVO:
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
        strategy: SequencingStrategy, current_time: float, intro_duration: float
    ) -> float:
        """Calculate animation start time based on sequencing strategy."""
        ...

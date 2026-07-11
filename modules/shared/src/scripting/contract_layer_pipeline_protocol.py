# PURPOSE: Protocol for layer pipeline helpers (classify, duration, path direction).
# Abstracts the static helper methods shared across capabilities that work with layers.
# TimelinePipeline and any other capability that needs these helpers must import
# this protocol — NOT the concrete LayerPipeline implementation.

from abc import ABC, abstractmethod
from typing import Dict, List

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassificationResult,
    LayerAnalysis,
    HierarchyResult,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    Orientation,
    PathDirection,
    LayerClassification,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    SequencingStrategy,
    ResultBox,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
)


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

    @staticmethod
    @abstractmethod
    def get_orientation(layer: LayerEntity) -> Orientation:
        """Get the orientation (HORIZONTAL/VERTICAL/SQUARE) of a layer."""
        ...

    @staticmethod
    @abstractmethod
    def sort_layers_by_z_index(layers: List[LayerEntity]) -> List[LayerEntity]:
        """Sort layers by their z-index value."""
        ...

    @staticmethod
    @abstractmethod
    def validate_psd_layers(layers: List[VisualLayer]) -> List[VisualLayer]:
        """Validate and filter PSD layers, removing invalid entries."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_complexity(layer: VisualLayer) -> float:
        """Calculate a complexity score for a layer."""
        ...

    @staticmethod
    @abstractmethod
    def analyze_layer(
        layer: LayerEntity, canvas_width: int, canvas_height: int
    ) -> LayerAnalysis:
        """Analyze a layer and return detailed analysis results."""
        ...

    @staticmethod
    @abstractmethod
    def analyze_layer_hierarchy(layers: List[dict]) -> ResultBox:
        """Analyze the hierarchy structure of layers."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_duration(
        layer: LayerEntity, canvas_width: int, canvas_height: int
    ) -> float:
        """Calculate the animation duration for a layer."""
        ...

    @staticmethod
    @abstractmethod
    def estimate_duration(layer_count: int, strategy: SequencingStrategy) -> float:
        """Estimate total duration for a given layer count and strategy."""
        ...

    @staticmethod
    @abstractmethod
    def classify_all_layers(
        layers: List[LayerEntity],
    ) -> Dict[str, LayerClassification]:
        """Classify all layers and return a dict mapping layer ID to classification."""
        ...

    @staticmethod
    @abstractmethod
    def analyze_layers(
        layers: List[LayerEntity], canvas_width: int, canvas_height: int
    ) -> List[LayerAnalysis]:
        """Analyze multiple layers and return analysis results."""
        ...

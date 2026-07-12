# PURPOSE: Protocol for layer pipeline helpers (classify, duration, path direction).
# Abstracts the static helper methods shared across capabilities that work with layers.
# TimelinePipeline and any other capability that needs these helpers must import
# this protocol — NOT the concrete LayerPipeline implementation.

from abc import ABC, abstractmethod
from collections.abc import MutableMapping, Sequence

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import Duration, ScalarVO
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassificationResult,
    LayerAnalysis,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    Orientation,
    PathDirection,
    LayerClassification,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    RevealStyleVO,
    CanvasWidthVO,
    CanvasHeightVO,
    LayerCountVO,
    SequenceIndexVO,
)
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
    def get_orientation(layer: LayerEntity) -> Orientation:
        """Get the orientation (HORIZONTAL/VERTICAL/SQUARE) of a layer."""
        ...

    @staticmethod
    @abstractmethod
    def sort_layers_by_z_index(layers: Sequence[LayerEntity]) -> Sequence[LayerEntity]:
        """Sort layers by their z-index value."""
        ...

    @staticmethod
    @abstractmethod
    def validate_psd_layers(layers: Sequence[VisualLayer]) -> Sequence[VisualLayer]:
        """Validate and filter PSD layers, removing invalid entries."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_complexity(layer: VisualLayer) -> ScalarVO:
        """Calculate a complexity score for a layer."""
        ...

    @staticmethod
    @abstractmethod
    def analyze_layer(
        layer: LayerEntity, canvas_width: CanvasWidthVO, canvas_height: CanvasHeightVO
    ) -> LayerAnalysis:
        """Analyze a layer and return detailed analysis results."""
        ...

    @staticmethod
    @abstractmethod
    def analyze_layer_hierarchy(layers: Sequence[MutableMapping[str, object]]) -> ResultBox:
        """Analyze the hierarchy structure of layers."""
        ...

    @staticmethod
    @abstractmethod
    def _calculate_max_depth(layers: Sequence[MutableMapping[str, object]]) -> int:
        """Calculate the maximum depth of the layer hierarchy."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_duration(
        layer: LayerEntity, canvas_width: CanvasWidthVO, canvas_height: CanvasHeightVO
    ) -> Duration:
        """Calculate the animation duration for a layer."""
        ...

    @staticmethod
    @abstractmethod
    def estimate_duration(layer_count: LayerCountVO, strategy: SequencingStrategy) -> Duration:
        """Estimate total duration for a given layer count and strategy."""
        ...

    @staticmethod
    @abstractmethod
    def classify_all_layers(
        layers: Sequence[LayerEntity],
    ) -> MutableMapping[str, LayerClassification]:
        """Classify all layers and return a dict mapping layer ID to classification."""
        ...

    @staticmethod
    @abstractmethod
    def analyze_layers(
        layers: Sequence[LayerEntity], canvas_width: CanvasWidthVO, canvas_height: CanvasHeightVO
    ) -> Sequence[LayerAnalysis]:
        """Analyze multiple layers and return analysis results."""
        ...

# PURPOSE: Protocol for layer pipeline capabilities.
# Abstracts the layer classification and analysis methods.

from abc import ABC, abstractmethod
from collections.abc import MutableMapping, Sequence

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import CountVO, Duration, ScalarVO
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassificationResult,
    LayerAnalysis,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    Orientation,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    CanvasWidthVO,
    CanvasHeightVO,
)
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ResultBox,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
)


class LayerPipelineProtocol(ABC):
    """Protocol for layer pipeline capabilities.

    Classes that handle layer classification and analysis must
    implement this protocol.
    """

    @staticmethod
    @abstractmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult:
        """Classify a single layer and return a ClassificationResult."""
        ...

    @staticmethod
    @abstractmethod
    def get_orientation(layer: LayerEntity) -> Orientation:
        """Get the orientation (HORIZONTAL/VERTICAL/SQUARE) of a layer."""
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
    def _calculate_max_depth(layers: Sequence[MutableMapping[str, object]]) -> CountVO:
        """Calculate the maximum depth of the layer hierarchy."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_duration(
        layer: LayerEntity, canvas_width: CanvasWidthVO, canvas_height: CanvasHeightVO
    ) -> Duration:
        """Calculate the animation duration for a layer."""
        ...

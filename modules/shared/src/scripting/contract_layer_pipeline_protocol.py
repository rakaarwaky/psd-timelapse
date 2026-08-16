# PURPOSE: Protocol for layer pipeline capabilities.
# Abstracts the layer classification and analysis methods.

from abc import ABC, abstractmethod
from collections.abc import MutableMapping, Sequence

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_base_entity import BaseEntity
from modules.shared.src.common.taxonomy_common_vo import (
    CountVO,
    LayerId,
    ScalarVO,
)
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
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Uuid


class LayerPipelineProtocol(ABC):
    """Protocol for layer pipeline capabilities.

    Classes that handle layer classification and analysis must
    implement this protocol.
    """

    entity_base_type: type[BaseEntity]

    @staticmethod
    @abstractmethod
    def classify_layer(
        layer: VisualLayer | LayerEntity | Sequence[VisualLayer | LayerEntity],
        canvas_width: int = 0,
        canvas_height: int = 0,
    ) -> ClassificationResult | dict[LayerId | Uuid, ClassificationResult] | None:
        """Classify a single layer and return a ClassificationResult."""
        ...

    @staticmethod
    @abstractmethod
    def get_orientation(layer: VisualLayer | LayerEntity) -> Orientation:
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
        layer: VisualLayer | LayerEntity | Sequence[VisualLayer | LayerEntity],
        canvas_width: int = 0,
        canvas_height: int = 0,
    ) -> LayerAnalysis | list[LayerAnalysis] | None:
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
        layer: VisualLayer | LayerEntity,
        canvas_width: CanvasWidthVO | int,
        canvas_height: CanvasHeightVO | int,
    ) -> float:
        """Calculate the animation duration for a layer."""
        ...

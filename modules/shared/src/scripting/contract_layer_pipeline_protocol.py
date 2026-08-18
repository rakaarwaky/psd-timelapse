from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import Duration
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import ClassificationResult


class LayerPipelineProtocol(ABC):
    """Contract for the layer decisions required by the active pipeline."""

    @staticmethod
    @abstractmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult:
        """Classify one PSD layer as static, brush, or drag."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_duration(layer: VisualLayer) -> Duration:
        """Calculate the sequential reveal duration for one layer."""
        ...

    @staticmethod
    @abstractmethod
    def _calculate_clip_duration(layer: VisualLayer) -> Duration:
        """Calculate the post-reveal silhouette clip duration internally."""
        ...

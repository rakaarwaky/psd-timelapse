from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_vo import ClassificationResult


class LayerClassifierProtocol(ABC):
    """Contract for extracting and classifying PSD layers (FR-002)."""

    @staticmethod
    @abstractmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult:
        """Classify one PSD layer as static, brush, or drag."""
        ...

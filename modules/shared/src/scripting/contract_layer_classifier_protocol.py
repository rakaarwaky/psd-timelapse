from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_layer_vo import LayerVO
from modules.shared.src.scripting.taxonomy_scripting_vo import ClassificationResult


class LayerClassifierProtocol(ABC):
    """Contract for extracting and classifying PSD layers (FR-002)."""

    @staticmethod
    @abstractmethod
    def classify_layer(layer: LayerVO) -> ClassificationResult:
        """Classify one PSD layer as static, brush, or drag."""
        ...

    @staticmethod
    @abstractmethod
    def resolve_source_direction(
        layer: LayerVO, axis: str, previous: str | None
    ) -> str:
        """Choose a stable semantic source direction for one artwork layer."""
        ...

from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Protocol for analyzing layer complexity



from ..compositor.taxonomy_compositor_layer_entity import VisualLayer
from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ComplexityScore


class LayerAnalyzerProtocol(ABC):
    """Protocol for analyzing layer complexity from layer and document."""

    @abstractmethod
    def analyze(
        self, layer: VisualLayer, document: DocumentEntity
    ) -> ComplexityScore: ...

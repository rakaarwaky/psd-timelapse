# PURPOSE: Protocol for analyzing layer complexity

from typing import Protocol, runtime_checkable

from ..compositor.taxonomy_compositor_layer_entity import VisualLayer
from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ComplexityScore


@runtime_checkable
class LayerAnalyzerProtocol(Protocol):
    """Protocol for analyzing layer complexity from layer and document."""

    def analyze(
        self, layer: VisualLayer, document: DocumentEntity
    ) -> ComplexityScore: ...

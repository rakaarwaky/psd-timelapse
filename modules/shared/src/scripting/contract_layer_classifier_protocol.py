# PURPOSE: Protocol for classifying PSD layers

from typing import List, Protocol, runtime_checkable

from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ClassifiedLayer


@runtime_checkable
class LayerClassifierProtocol(Protocol):
    """Protocol for classifying layers."""

    def classify(self, document: DocumentEntity) -> List[ClassifiedLayer]: ...

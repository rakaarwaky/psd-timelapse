from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Protocol for classifying PSD layers

from typing import List

from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ClassifiedLayer


class LayerClassifierProtocol(ABC):
    """Protocol for classifying layers."""

    @abstractmethod
    def classify(self, document: DocumentEntity) -> List[ClassifiedLayer]: ...

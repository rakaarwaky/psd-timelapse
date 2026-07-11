# PURPOSE: Protocol for classifying PSD layers

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import LayerCollectionVO
from .taxonomy_scripting_document_entity import DocumentEntity


class LayerClassifierProtocol(ABC):
    """Protocol for classifying layers."""

    @abstractmethod
    def classify(self, document: DocumentEntity) -> LayerCollectionVO: ...

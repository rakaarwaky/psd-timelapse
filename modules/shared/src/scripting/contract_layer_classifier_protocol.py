from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import VisualLayer, ScalarVO, LayerCollectionVO
# PURPOSE: Protocol for classifying PSD layers



from .taxonomy_scripting_document_entity import DocumentEntity
from .taxonomy_scripting_analysis_vo import ClassifiedLayer


class LayerClassifierProtocol(ABC):
    """Protocol for classifying layers."""

    @abstractmethod
    def classify(self, document: DocumentEntity) -> LayerCollectionVO: ...

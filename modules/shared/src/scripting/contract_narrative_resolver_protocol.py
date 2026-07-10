from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import VisualLayer, LayerCollectionVO
# PURPOSE: Protocol for resolving narrative from classified layers



from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative


class NarrativeResolverProtocol(ABC):
    """Protocol for resolving a design narrative from classified layers."""

    @abstractmethod
    def resolve(self, classified_layers: LayerCollectionVO) -> DesignNarrative: ...

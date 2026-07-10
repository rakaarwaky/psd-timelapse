from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Protocol for resolving narrative from classified layers

from typing import List

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative


class NarrativeResolverProtocol(ABC):
    """Protocol for resolving a design narrative from classified layers."""

    @abstractmethod
    def resolve(self, classified_layers: List[ClassifiedLayer]) -> DesignNarrative: ...

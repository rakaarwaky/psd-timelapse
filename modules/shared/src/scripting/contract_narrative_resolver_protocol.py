# PURPOSE: Protocol for resolving narrative from classified layers

from typing import List, Protocol, runtime_checkable

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative


@runtime_checkable
class NarrativeResolverProtocol(Protocol):
    """Protocol for resolving a design narrative from classified layers."""

    def resolve(self, classified_layers: List[ClassifiedLayer]) -> DesignNarrative: ...

# PURPOSE: Protocol for building timeline from narrative and classified layers

from typing import List, Protocol, runtime_checkable

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative
from .taxonomy_scripting_shared_vo import Timeline


@runtime_checkable
class TimelineBuilderProtocol(Protocol):
    """Protocol for building a timeline from narrative and classified layers."""

    def build(
        self, narrative: DesignNarrative, classified_layers: List[ClassifiedLayer]
    ) -> Timeline: ...

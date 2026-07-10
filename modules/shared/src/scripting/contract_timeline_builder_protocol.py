from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Protocol for building timeline from narrative and classified layers

from typing import List

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative
from .taxonomy_scripting_shared_vo import Timeline


class TimelineBuilderProtocol(ABC):
    """Protocol for building a timeline from narrative and classified layers."""

    @abstractmethod
    def build(
        self, narrative: DesignNarrative, classified_layers: List[ClassifiedLayer]
    ) -> Timeline: ...

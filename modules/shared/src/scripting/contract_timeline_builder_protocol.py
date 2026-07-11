from abc import ABC, abstractmethod
# PURPOSE: Protocol for building timeline from narrative and classified layers

from typing import Dict, List, Optional

from .taxonomy_scripting_analysis_vo import ClassifiedLayer
from .taxonomy_scripting_vo import DesignNarrative, SequencingStrategy, SequencePlan
from .taxonomy_scripting_shared_vo import Timeline
from .taxonomy_scripting_document_entity import LayerEntity
from .taxonomy_scripting_timeline_vo import TimelineEntity, RenderSegment
from .taxonomy_scripting_validation_vo import ValidationRule
from modules.shared.src.common.taxonomy_common_vo import QualityPreset, Duration, FrameRate


class TimelineBuilderProtocol(ABC):
    """Protocol for building a timeline from narrative and classified layers."""

    @abstractmethod
    def build(
        self, narrative: DesignNarrative, classified_layers: List[ClassifiedLayer]
    ) -> Timeline: ...

    @staticmethod
    @abstractmethod
    def create_timeline(
        layers: List[LayerEntity],
        strategy: Optional[SequencingStrategy] = None,
        config: Optional[Dict[str, float]] = None,
    ) -> TimelineEntity:
        """Create a timeline entity from a list of layers."""
        ...

    @staticmethod
    @abstractmethod
    def plan_timeline(
        layers: List[LayerEntity],
        classify_fn: object,
        strategy: SequencingStrategy = None,
    ) -> TimelineEntity:
        """Plan a timeline using an injected classify function."""
        ...

    @staticmethod
    @abstractmethod
    def plan_smart_timeline(
        layers: List[LayerEntity],
        analyze_fn: object,
        canvas_width: int,
        canvas_height: int,
        gap_seconds: float = 0.5,
        exclude_bottom_layer: bool = True,
    ) -> TimelineEntity:
        """Plan a smart timeline with analysis-driven durations."""
        ...

    @staticmethod
    @abstractmethod
    def build_sequence_plan(
        narrative: DesignNarrative,
        timeline: TimelineEntity,
        layers: List[LayerEntity],
        fps: int = 24,
        quality: QualityPreset = None,
    ) -> SequencePlan:
        """Build a complete sequence plan from narrative and timeline."""
        ...

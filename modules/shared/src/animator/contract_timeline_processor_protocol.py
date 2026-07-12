# PURPOSE: Protocol for timeline processor capabilities.

from abc import ABC, abstractmethod
from typing import Iterator, List

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    ActionCategory,
    AnimationPlan,
    LayerEntity,
    LayerTiming,
    RenderFrame,
    TemporalEnforcerState,
    TemporalEvent,
    TimelineAggregate,
    WorldId,
)
from modules.shared.src.common.taxonomy_common_vo import Duration


class TimelineProcessorProtocol(ABC):
    """Protocol for timeline processor capabilities."""

    @staticmethod
    @abstractmethod
    def calculate_timeline(
        plan: AnimationPlan, world_id: WorldId, validate_causality: bool = True
    ) -> TimelineAggregate: ...

    @staticmethod
    @abstractmethod
    def prepare_timeline_actions(
        layers: List[LayerEntity],
        canvas_width: int,
        canvas_height: int,
        action_sequencing: object = None,
    ) -> List[dict[str, object]]: ...

    @staticmethod
    @abstractmethod
    def calculate_layer_timings(
        layers: List[LayerEntity],
        canvas_width: int,
        canvas_height: int,
        fps: int = 24,
        min_reveal_seconds: float = 0.5,
        max_reveal_seconds: float = 8.0,
        hold_seconds: float = 0.2,
    ) -> List[LayerTiming]: ...

    @staticmethod
    @abstractmethod
    def compute_total_duration(
        timings: List[LayerTiming],
        fps: int = 24,
    ) -> Duration: ...

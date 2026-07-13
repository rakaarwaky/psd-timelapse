# PURPOSE: Protocol for timeline processor capabilities.

from abc import ABC, abstractmethod
from typing import Iterator, List, Optional

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    ActionCategory,
    AnimationPlan,
    AnimatorConfig,
    AnimatorEntity,
    LayerEntity,
    LayerTiming,
    RenderFrame,
    TemporalEnforcerState,
    TemporalEvent,
    TimelineAggregate,
    WorldId,
)
from modules.shared.src.common.contract_adapter_port import (
    CompositorPort,
    RendererPort,
    TimePort,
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
        fps: int = 30,
        min_reveal_seconds: float = 0.5,
        max_reveal_seconds: float = 8.0,
        hold_seconds: float = 0.2,
    ) -> List[LayerTiming]: ...

    @staticmethod
    @abstractmethod
    def compute_total_duration(
        timings: List[LayerTiming],
        fps: int = 30,
    ) -> Duration: ...

    @staticmethod
    @abstractmethod
    def compute_complexity_score(
        layer: LayerEntity,
        canvas_width: int,
        canvas_height: int,
    ) -> float: ...

    @staticmethod
    @abstractmethod
    def determine_action_category(
        layer: LayerEntity,
        complexity: float,
    ) -> ActionCategory: ...

    @staticmethod
    @abstractmethod
    def create_temporal_enforcer_state() -> TemporalEnforcerState: ...

    @staticmethod
    @abstractmethod
    def record_event(state: TemporalEnforcerState, event: TemporalEvent) -> bool: ...

    @staticmethod
    @abstractmethod
    def get_frame_dependencies(
        state: TemporalEnforcerState, frame_num: int
    ) -> List[TemporalEvent]: ...

    @staticmethod
    @abstractmethod
    def describe_module() -> str: ...

    @staticmethod
    @abstractmethod
    def initialize_layer_state(layer: object) -> object: ...

    @staticmethod
    @abstractmethod
    def iterate_layer_states(
        layer: LayerEntity,
        timeline_info: dict[str, object],
        controller: object,
    ) -> Iterator[RenderFrame]: ...

    @staticmethod
    @abstractmethod
    def animator_to_summary(animator: AnimatorEntity) -> dict: ...

    @staticmethod
    @abstractmethod
    def get_layer_state(animator: AnimatorEntity, layer_id: str) -> Optional[dict]: ...

    @staticmethod
    @abstractmethod
    def count_active_layers(animator: AnimatorEntity) -> int: ...

    @staticmethod
    @abstractmethod
    def create_animator(
        width: int = 1080,
        height: int = 1920,
        config: AnimatorConfig | None = None,
        compositor_port: CompositorPort | None = None,
        renderer_port: RendererPort | None = None,
        time_port: TimePort | None = None,
    ) -> object: ...

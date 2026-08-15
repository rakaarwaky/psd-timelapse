# PURPOSE: Protocol for building timeline from narrative and classified layers

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Dict, List, Optional

from .taxonomy_scripting_analysis_vo import ClassifiedLayer, ClassificationResult, LayerAnalysis
from .taxonomy_scripting_vo import DesignNarrative, SequencingStrategy, SequencePlan
from .taxonomy_scripting_document_entity import LayerEntity
from .taxonomy_scripting_timeline_vo import TimelineEntity, ViewportEntity, CameraAction, CameraType
from .taxonomy_scripting_world_entity import WorldEntity
from .taxonomy_scripting_psd_vo import FrameRatePresetVO, LayerCountVO
from modules.shared.src.common.taxonomy_common_vo import QualityPreset, Duration, FrameRate


class TimelineBuilderProtocol(ABC):
    """Protocol for building a timeline from narrative and classified layers."""

    @abstractmethod
    def build(
        self,
        narrative: DesignNarrative,
        classified_layers: List[ClassifiedLayer],
        calculate_duration_fn: Optional[Callable[..., float]] = None,
    ) -> TimelineEntity: ...

    @staticmethod
    @abstractmethod
    def create_timeline(
        layers: List[LayerEntity],
        classify_fn: Callable[[LayerEntity], ClassificationResult],
        strategy: Optional[SequencingStrategy] = None,
        config: Optional[Dict[str, float]] = None,
        calculate_duration_fn: Optional[Callable[..., float]] = None,
    ) -> TimelineEntity:
        """Create a timeline entity from a list of layers."""
        ...

    @staticmethod
    @abstractmethod
    def plan_timeline(
        layers: List[LayerEntity],
        classify_fn: Callable[[LayerEntity], ClassificationResult],
        strategy: Optional[SequencingStrategy] = None,
    ) -> TimelineEntity:
        """Plan a timeline using an injected classify function."""
        ...

    @staticmethod
    @abstractmethod
    def plan_smart_timeline(
        layers: List[LayerEntity],
        analyze_fn: Callable[[LayerEntity, int, int], LayerAnalysis],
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
        quality: Optional[QualityPreset] = None,
    ) -> SequencePlan:
        """Build a complete sequence plan from narrative and timeline."""
        ...

    @staticmethod
    @abstractmethod
    def plan_smooth_camera_move(
        source: ViewportEntity,
        target: WorldEntity,
        camera_type: CameraType = CameraType.FREE,
        duration: Duration = Duration(seconds=2.0),
    ) -> CameraAction:
        """Plan a smooth camera move between two entities."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_viewport_bounds(world: WorldEntity) -> ViewportEntity:
        """Calculate viewport bounds from a world entity."""
        ...

    @staticmethod
    @abstractmethod
    def resolve_frame_rate(fps: FrameRate) -> FrameRate:
        """Resolve a frame rate to a FrameRate value object."""
        ...

    @staticmethod
    @abstractmethod
    def resolve_preset(preset: FrameRatePresetVO) -> FrameRate:
        """Resolve a named preset string to a FrameRate."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_to_seconds(frame_count: LayerCountVO, rate: FrameRate) -> Duration:
        """Convert frame count to seconds using the given frame rate."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_to_frames(duration: Duration, rate: FrameRate) -> LayerCountVO:
        """Convert duration in seconds to frame count."""
        ...


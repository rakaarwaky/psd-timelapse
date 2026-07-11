# PURPOSE: Protocol for resolving narrative from classified layers

from abc import ABC, abstractmethod
from collections.abc import MutableMapping, Sequence
from typing import Optional

from ..common.taxonomy_common_vo import FrameRate, LayerCollectionVO, Duration
from .taxonomy_scripting_vo import DesignNarrative, SimulationMode, SequencePlan as SequencePlanValue
from .taxonomy_scripting_document_entity import LayerEntity
from .taxonomy_scripting_analysis_vo import ClassificationResult
from .taxonomy_scripting_timeline_vo import ViewportEntity, CameraAction, CameraType
from .taxonomy_scripting_world_entity import WorldEntity
from .taxonomy_scripting_validation_vo import ScriptDirectorConfig
from .taxonomy_scripting_psd_vo import LayerCountVO, ProjectKeyVO, FrameRatePresetVO
from .taxonomy_scripting_constant import DEFAULT_FPS, DEFAULT_PROJECT_KEY


class NarrativeResolverProtocol(ABC):
    """Protocol for resolving a design narrative from classified layers."""

    @abstractmethod
    def resolve(self, classified_layers: LayerCollectionVO) -> DesignNarrative: ...

    @staticmethod
    @abstractmethod
    def resolve_legacy_narrative_mode(value: object) -> SimulationMode:
        """Resolve a raw value into a SimulationMode enum."""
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

    @staticmethod
    @abstractmethod
    def create_narrative(
        layers: Sequence[LayerEntity],
        classifications: MutableMapping[str, ClassificationResult],
        simulation_mode: SimulationMode = SimulationMode.METHODICAL_CONSTRUCTION,
        config: Optional[ScriptDirectorConfig] = None,
    ) -> DesignNarrative:
        """Create a design narrative from layers and classifications."""
        ...

    @staticmethod
    @abstractmethod
    def plan_narrative_from_layers(
        layers: Sequence[LayerEntity],
        fps: FrameRate = FrameRate(fps=DEFAULT_FPS),
        project_key: ProjectKeyVO = ProjectKeyVO(value=DEFAULT_PROJECT_KEY),
    ) -> SequencePlanValue:
        """Plan a narrative sequence from raw layers."""
        ...

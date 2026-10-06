"""Public aggregate contract for the Compositor pipeline."""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from modules.shared.src.animator.contract_animator_aggregate import (
    AnimatorAggregate,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    ICameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_compositor_frame_composition_protocol import (
    CompositorFrameCompositionProtocol,
)
from modules.shared.src.compositor.contract_compositor_run_planning_protocol import (
    CompositorRunPlanningProtocol,
)
from modules.shared.src.compositor.contract_compositor_scene_assembly_protocol import (
    CompositorSceneAssemblyProtocol,
)
from modules.shared.src.compositor.contract_design_mockup_protocol import (
    DesignMockupProtocol,
)
from modules.shared.src.compositor.contract_interaction_ui_protocol import (
    InteractionUIProtocol,
)
from modules.shared.src.compositor.contract_photoshop_ui_protocol import (
    PhotoshopUIProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CompositedSceneVO,
    SceneFrame,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)


@dataclass(frozen=True)
class CompositorDependencies:
    """Wiring bundle of every collaborator one Compositor aggregate needs."""

    scripting: ScriptingAggregate
    animator: AnimatorAggregate
    canvas_mapping: CanvasMappingProtocol
    interaction_ui: InteractionUIProtocol
    photoshop_ui: PhotoshopUIProtocol
    design_mockup: DesignMockupProtocol
    camera_projection: ICameraProjectionProtocol
    config: PsdToMp4Config | None = None
    run_planning: CompositorRunPlanningProtocol | None = None
    scene_assembly: CompositorSceneAssemblyProtocol | None = None
    frame_composition: CompositorFrameCompositionProtocol | None = None


class CompositorAggregate(ABC):
    """Aggregate interface for one sequential scene-graph generation run."""

    @property
    @abstractmethod
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        ...

    @property
    @abstractmethod
    def stage(self) -> PipelineStage:
        """Return the active pipeline stage."""
        ...

    @abstractmethod
    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback for pipeline stage events."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Request cancellation at the next safe sequential boundary."""
        ...

    @abstractmethod
    def prepare_scene(self, psd_path: Path, work_dir: Path) -> CompositedSceneVO:
        """Plan manifests and resolve the run-static scene description.

        Raises:
            RunReservationError: another video already holds this reservation.
        """
        ...

    @abstractmethod
    def iter_frames(self, scene: CompositedSceneVO) -> Iterator[SceneFrame]:
        """Yield immutable frame descriptors on demand in monotonic order.

        Holds the one-video run reservation for the lifetime of the generator
        and releases it when the stream is exhausted or closed.

        Raises:
            RunReservationError: another video already holds this reservation.
        """
        ...


__all__ = ["CompositorAggregate", "CompositorDependencies"]

"""Public aggregate contract for the Compositor pipeline."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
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
from modules.shared.src.compositor.contract_technical_rendering_protocol import (
    TechnicalRenderingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import PsdToMp4Result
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
    camera_projection: CameraProjectionProtocol
    technical_rendering: TechnicalRenderingProtocol
    config: PsdToMp4Config | None = None


class CompositorAggregate(ABC):
    """Aggregate interface for one sequential PSD-to-MP4 render."""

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
        """Register a progress callback for stage and frame events."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Request cancellation at the next safe sequential boundary."""
        ...

    @abstractmethod
    def render(
        self, psd_path: Path, output_path: Path, work_dir: Path
    ) -> PsdToMp4Result:
        """Execute one PSD video through the declared dependency stages."""
        ...


__all__ = ["CompositorAggregate"]

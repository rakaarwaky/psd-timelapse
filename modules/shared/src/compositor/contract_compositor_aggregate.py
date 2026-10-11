"""Public aggregate contract for the Compositor pipeline.

AES402: exactly one public ``execute`` entry point over the feature. The
per-stage verbs live on the capability-seam protocol
(``contract_compositor_protocol.py``); the concrete orchestrator's
``execute`` dispatches on the request operation enum and delegates to its
own capability implementation.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

from modules.shared.src.animator.contract_animator_aggregate import (
    AnimatorAggregate,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PsdToMp4Config,
)
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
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
    CompositorRequestVO,
    CompositorResponseVO,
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
    camera_projection: CameraProjectionProtocol
    config: PsdToMp4Config | None = None
    run_planning: CompositorRunPlanningProtocol | None = None
    scene_assembly: CompositorSceneAssemblyProtocol | None = None
    frame_composition: CompositorFrameCompositionProtocol | None = None


class CompositorAggregate(ABC):
    """Single entry point over the Compositor feature."""

    @abstractmethod
    def execute(
        self,
        request: CompositorRequestVO,
    ) -> CompositorResponseVO:
        """Run one requested Compositor verb and return its response envelope."""
        ...


__all__ = ["CompositorAggregate", "CompositorDependencies"]

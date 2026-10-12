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
    ICameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    ICanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_compositor_frame_composition_protocol import (
    ICompositorFrameCompositionProtocol,
)
from modules.shared.src.compositor.contract_compositor_run_planning_protocol import (
    ICompositorRunPlanningProtocol,
)
from modules.shared.src.compositor.contract_compositor_scene_assembly_protocol import (
    ICompositorSceneAssemblyProtocol,
)
from modules.shared.src.compositor.contract_design_mockup_protocol import (
    IDesignMockupProtocol,
)
from modules.shared.src.compositor.contract_interaction_ui_protocol import (
    IInteractionUIProtocol,
)
from modules.shared.src.compositor.contract_photoshop_ui_protocol import (
    IPhotoshopUIProtocol,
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
    canvas_mapping: ICanvasMappingProtocol
    interaction_ui: IInteractionUIProtocol
    photoshop_ui: IPhotoshopUIProtocol
    design_mockup: IDesignMockupProtocol
    camera_projection: ICameraProjectionProtocol
    config: PsdToMp4Config | None = None
    run_planning: ICompositorRunPlanningProtocol | None = None
    scene_assembly: ICompositorSceneAssemblyProtocol | None = None
    frame_composition: ICompositorFrameCompositionProtocol | None = None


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

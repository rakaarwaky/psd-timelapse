"""Composition root for the Compositor feature."""

from __future__ import annotations

from typing import cast

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.compositor.src.agent_compositor_orchestrator import (
    CompositorOrchestrator,
)
from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.capabilities_canvas_mapping import CapabilitiesCanvasMapping
from modules.compositor.src.capabilities_compositor_debug import (
    CompositorDebugAggregateImpl,
)
from modules.compositor.src.capabilities_compositor_frame_composition import (
    CapabilitiesCompositorFrameComposition,
)
from modules.compositor.src.capabilities_compositor_run_planning import (
    CapabilitiesCompositorRunPlanning,
)
from modules.compositor.src.capabilities_compositor_runner import (
    CompositorCapability,
)
from modules.compositor.src.capabilities_compositor_scene_assembly import (
    CapabilitiesCompositorSceneAssembly,
)
from modules.compositor.src.capabilities_debug_inspection import (
    CapabilitiesDebugInspection,
)
from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.compositor.src.capabilities_interaction_ui import CapabilitiesInteractionUI
from modules.compositor.src.capabilities_photoshop_ui import CapabilitiesPhotoshopUI
from modules.compositor.src.contract_camera_projection_protocol import (
    ICameraProjectionProtocol,
)
from modules.compositor.src.contract_canvas_mapping_protocol import (
    ICanvasMappingProtocol,
)
from modules.compositor.src.contract_compositor_debug_protocol import (
    ICompositorDebugProtocol,
)
from modules.compositor.src.contract_compositor_frame_composition_protocol import (
    ICompositorFrameCompositionProtocol,
)
from modules.compositor.src.contract_compositor_run_planning_protocol import (
    ICompositorRunPlanningProtocol,
)
from modules.compositor.src.contract_compositor_scene_assembly_protocol import (
    ICompositorSceneAssemblyProtocol,
)
from modules.compositor.src.contract_design_mockup_protocol import (
    IDesignMockupProtocol,
)
from modules.compositor.src.contract_interaction_ui_protocol import (
    IInteractionUIProtocol,
)
from modules.compositor.src.contract_photoshop_ui_protocol import (
    IPhotoshopUIProtocol,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.contract_animator_protocol import (
    IAnimatorProtocol,
)
from modules.shared.src.contract_compositor_aggregate import (
    CompositorAggregate,
    CompositorDependencies,
)
from modules.shared.src.contract_compositor_debug_aggregate import (
    CompositorDebugAggregate,
)
from modules.shared.src.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.contract_scripting_protocol import (
    IScriptingProtocol,
)


class CompositorContainer:
    """Wire Compositor capabilities and upstream feature aggregates."""

    def __init__(
        self,
        scripting: ScriptingAggregate | None = None,
        animator: AnimatorAggregate | None = None,
        config: PsdToMp4Config | None = None,
    ) -> None:
        scripting_aggregate = scripting or ScriptingContainer().orchestrator
        animator_aggregate = animator or AnimatorContainer().orchestrator
        (
            canvas_mapping,
            camera_projection,
            interaction_ui,
            photoshop_ui,
            design_mockup,
            debug_inspection,
            run_planning,
            scene_assembly,
            frame_composition,
        ) = self._create_capabilities()
        render_config = config or PsdToMp4Config()
        self._scripting = scripting_aggregate
        self._animator = animator_aggregate
        self._canvas_mapping = canvas_mapping
        self._interaction_ui = interaction_ui
        self._photoshop_ui = photoshop_ui
        self._design_mockup = design_mockup
        self._camera_projection = camera_projection
        self._debug_inspection = debug_inspection
        self._run_planning = run_planning
        self._scene_assembly = scene_assembly
        self._frame_composition = frame_composition
        self._capabilities = self._wire_capabilities(
            canvas_mapping=canvas_mapping,
            interaction_ui=interaction_ui,
            photoshop_ui=photoshop_ui,
            design_mockup=design_mockup,
            camera_projection=camera_projection,
            debug_inspection=debug_inspection,
            run_planning=run_planning,
            scene_assembly=scene_assembly,
            frame_composition=frame_composition,
        )
        dependencies = CompositorDependencies(
            scripting=scripting_aggregate,
            animator=animator_aggregate,
            canvas_mapping=canvas_mapping,
            interaction_ui=interaction_ui,
            photoshop_ui=photoshop_ui,
            design_mockup=design_mockup,
            camera_projection=camera_projection,
            config=render_config,
            run_planning=run_planning,
            scene_assembly=scene_assembly,
            frame_composition=frame_composition,
        )
        debug_aggregate: CompositorDebugAggregate = CompositorDebugAggregateImpl(
            scripting=cast(IScriptingProtocol, scripting_aggregate),
            animator=cast(IAnimatorProtocol, animator_aggregate),
            design_mockup=design_mockup,
            photoshop_ui=photoshop_ui,
            interaction_ui=interaction_ui,
            debug_inspection=debug_inspection,
        )
        self._orchestrator = self._build_orchestrator(dependencies)
        self._debug_aggregate = debug_aggregate

    @staticmethod
    def _create_capabilities() -> tuple[
        CapabilitiesCanvasMapping,
        CapabilitiesCameraProjection,
        CapabilitiesInteractionUI,
        CapabilitiesPhotoshopUI,
        CapabilitiesDesignMockup,
        CapabilitiesDebugInspection,
        CapabilitiesCompositorRunPlanning,
        CapabilitiesCompositorSceneAssembly,
        CapabilitiesCompositorFrameComposition,
    ]:
        """Instantiate all capability collaborators."""
        canvas_mapping = CapabilitiesCanvasMapping()
        camera_projection = CapabilitiesCameraProjection()
        interaction_ui = CapabilitiesInteractionUI()
        photoshop_ui = CapabilitiesPhotoshopUI()
        design_mockup = CapabilitiesDesignMockup()
        # Deferred import: the module chain this pulls in (the renderer
        # package __init__ over the GPU blend/FBO value objects) touches the
        # OpenGL platform layer at import time, which crashes on headless
        # environments with no EGL/GL context. CapabilitiesDebugInspection
        # does not need the adapter at construction time, so load it inside
        # the method where the instance is actually wired up.
        from modules.renderer.src.capabilities_rasterizer_adapter import (
            SoftwareRasterizerAdapter,
        )

        debug_inspection = CapabilitiesDebugInspection(
            rasterizer=SoftwareRasterizerAdapter()
        )
        run_planning = CapabilitiesCompositorRunPlanning()
        scene_assembly = CapabilitiesCompositorSceneAssembly(
            design_mockup=design_mockup,
            canvas_mapping=canvas_mapping,
        )
        frame_composition = CapabilitiesCompositorFrameComposition(
            interaction_ui=interaction_ui,
            photoshop_ui=photoshop_ui,
            design_mockup=design_mockup,
            camera_projection=camera_projection,
        )
        return (
            canvas_mapping,
            camera_projection,
            interaction_ui,
            photoshop_ui,
            design_mockup,
            debug_inspection,
            run_planning,
            scene_assembly,
            frame_composition,
        )

    @staticmethod
    def _wire_capabilities(
        *,
        canvas_mapping: CapabilitiesCanvasMapping,
        interaction_ui: CapabilitiesInteractionUI,
        photoshop_ui: CapabilitiesPhotoshopUI,
        design_mockup: CapabilitiesDesignMockup,
        camera_projection: CapabilitiesCameraProjection,
        debug_inspection: CapabilitiesDebugInspection,
        run_planning: CapabilitiesCompositorRunPlanning,
        scene_assembly: CapabilitiesCompositorSceneAssembly,
        frame_composition: CapabilitiesCompositorFrameComposition,
    ) -> dict[str, object]:
        """Collect wired capability instances into a lookup dict."""
        return {
            "canvas_mapping": canvas_mapping,
            "interaction_ui": interaction_ui,
            "photoshop_ui": photoshop_ui,
            "design_mockup": design_mockup,
            "camera_projection": camera_projection,
            "debug_inspection": debug_inspection,
            "run_planning": run_planning,
            "scene_assembly": scene_assembly,
            "frame_composition": frame_composition,
        }

    @staticmethod
    def _build_orchestrator(
        dependencies: CompositorDependencies,
    ) -> CompositorOrchestrator:
        """Assemble the Compositor aggregate from wired dependencies."""
        capability = CompositorCapability(
            scripting=dependencies.scripting,
            animator=dependencies.animator,
            run_planning=dependencies.run_planning,
            scene_assembly=dependencies.scene_assembly,
            frame_composition=dependencies.frame_composition,
            config=dependencies.config,
        )
        return CompositorOrchestrator(
            capability=capability,
            run_planning=cast(ICompositorRunPlanningProtocol, dependencies.run_planning),
            scene_assembly=cast(ICompositorSceneAssemblyProtocol, dependencies.scene_assembly),
            frame_composition=cast(ICompositorFrameCompositionProtocol, dependencies.frame_composition),
            camera_projection=dependencies.camera_projection,
            design_mockup=dependencies.design_mockup,
            canvas_mapping=dependencies.canvas_mapping,
        )

    @property
    def scripting(self) -> ScriptingAggregate:
        """Return the injected Scripting aggregate."""
        return self._scripting

    @property
    def animator(self) -> AnimatorAggregate:
        """Return the injected Animator aggregate."""
        return self._animator

    @property
    def canvas_mapping(self) -> ICanvasMappingProtocol:
        """Return the injected canvas-mapping capability."""
        return self._canvas_mapping

    @property
    def interaction_ui(self) -> IInteractionUIProtocol:
        """Return the injected Interaction UI capability."""
        return self._interaction_ui

    @property
    def photoshop_ui(self) -> IPhotoshopUIProtocol:
        """Return the injected Photoshop UI capability."""
        return self._photoshop_ui

    @property
    def design_mockup(self) -> IDesignMockupProtocol:
        """Return the injected Design Mockup capability."""
        return self._design_mockup

    @property
    def camera_projection(self) -> ICameraProjectionProtocol:
        """Return the injected Camera Projection capability."""
        return self._camera_projection

    @property
    def debug_inspection(self) -> ICompositorDebugProtocol:
        """Return the visual-debug composition capability."""
        return self._debug_inspection

    @property
    def debug_aggregate(self) -> CompositorDebugAggregate:
        """Return the compositor debug aggregate wiring the four debug protocols."""
        return self._debug_aggregate

    @property
    def run_planning(self) -> ICompositorRunPlanningProtocol:
        """Return the manifest run-planning capability."""
        return self._run_planning

    @property
    def scene_assembly(self) -> ICompositorSceneAssemblyProtocol:
        """Return the static scene-assembly capability."""
        return self._scene_assembly

    @property
    def frame_composition(self) -> ICompositorFrameCompositionProtocol:
        """Return the per-frame scene-composition capability."""
        return self._frame_composition

    @property
    def orchestrator(self) -> CompositorAggregate:
        """Return the Compositor aggregate."""
        return self._orchestrator

    @property
    def capabilities(self) -> dict[str, object]:
        """Return the wired capability instances."""
        return dict(self._capabilities)


def build_compositor_feature(
    scripting: ScriptingAggregate | None = None,
    animator: AnimatorAggregate | None = None,
    config: PsdToMp4Config | None = None,
) -> dict[str, object]:
    """Build the Compositor feature graph for an application entry point."""
    container = CompositorContainer(
        scripting=scripting,
        animator=animator,
        config=config,
    )
    return {
        "capabilities": container.capabilities,
        "compositor_orchestrator": container.orchestrator,
        "container": container,
    }


__all__ = ["CompositorContainer", "build_compositor_feature"]

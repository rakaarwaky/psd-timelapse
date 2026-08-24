"""Composition root for the Compositor feature."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

from PIL import Image

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.compositor.src.agent_compositor_orchestrator import CompositorOrchestrator
from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.capabilities_canvas_mapping import CapabilitiesCanvasMapping
from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.compositor.src.capabilities_interaction_ui import CapabilitiesInteractionUI
from modules.compositor.src.capabilities_photoshop_ui import CapabilitiesPhotoshopUI
from modules.compositor.src.capabilities_technical_rendering import (
    CapabilitiesTechnicalRendering,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
    CompositorDependencies,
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
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)

_gpu_release: Callable[[], None] | None
_gpu_render_frame: Callable[[SceneFrame], Image.Image] | None

try:
    from modules.compositor.src.utility_gpu_rasterizer import (
        release as _gpu_release,
    )
    from modules.compositor.src.utility_gpu_rasterizer import (
        render_frame as _gpu_render_frame,
    )
except ImportError:
    _gpu_release = None
    _gpu_render_frame = None

if TYPE_CHECKING:
    from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame


def _select_renderer_callables() -> tuple[
    Callable[[SceneFrame], Image.Image] | None,
    Callable[[], None] | None,
]:
    """Detect the raster backend once and return (render_fn, release_fn)."""
    return _gpu_render_frame, _gpu_release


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
            technical_rendering,
        ) = self._create_capabilities()
        render_config = config or PsdToMp4Config()
        self._scripting = scripting_aggregate
        self._animator = animator_aggregate
        self._canvas_mapping = canvas_mapping
        self._interaction_ui = interaction_ui
        self._photoshop_ui = photoshop_ui
        self._design_mockup = design_mockup
        self._camera_projection = camera_projection
        self._technical_rendering = technical_rendering
        self._capabilities = self._wire_capabilities(
            canvas_mapping=canvas_mapping,
            interaction_ui=interaction_ui,
            photoshop_ui=photoshop_ui,
            design_mockup=design_mockup,
            camera_projection=camera_projection,
            technical_rendering=technical_rendering,
        )
        dependencies = CompositorDependencies(
            scripting=scripting_aggregate,
            animator=animator_aggregate,
            canvas_mapping=canvas_mapping,
            interaction_ui=interaction_ui,
            photoshop_ui=photoshop_ui,
            design_mockup=design_mockup,
            camera_projection=camera_projection,
            technical_rendering=technical_rendering,
            config=render_config,
        )
        self._orchestrator = self._build_orchestrator(dependencies)

    @staticmethod
    def _create_capabilities() -> tuple[
        CapabilitiesCanvasMapping,
        CapabilitiesCameraProjection,
        CapabilitiesInteractionUI,
        CapabilitiesPhotoshopUI,
        CapabilitiesDesignMockup,
        CapabilitiesTechnicalRendering,
    ]:
        """Instantiate all capability collaborators."""
        canvas_mapping = CapabilitiesCanvasMapping()
        camera_projection = CapabilitiesCameraProjection()
        interaction_ui = CapabilitiesInteractionUI(canvas_mapping=canvas_mapping)
        photoshop_ui = CapabilitiesPhotoshopUI()
        design_mockup = CapabilitiesDesignMockup(
            canvas_mapping=canvas_mapping,
            camera_projection=camera_projection,
        )
        render_fn, release_fn = _select_renderer_callables()
        technical_rendering = CapabilitiesTechnicalRendering(
            render_fn=render_fn,
            release_fn=release_fn,
        )
        return (
            canvas_mapping,
            camera_projection,
            interaction_ui,
            photoshop_ui,
            design_mockup,
            technical_rendering,
        )

    @staticmethod
    def _wire_capabilities(
        *,
        canvas_mapping: CapabilitiesCanvasMapping,
        interaction_ui: CapabilitiesInteractionUI,
        photoshop_ui: CapabilitiesPhotoshopUI,
        design_mockup: CapabilitiesDesignMockup,
        camera_projection: CapabilitiesCameraProjection,
        technical_rendering: CapabilitiesTechnicalRendering,
    ) -> dict[str, object]:
        """Collect wired capability instances into a lookup dict."""
        return {
            "canvas_mapping": canvas_mapping,
            "interaction_ui": interaction_ui,
            "photoshop_ui": photoshop_ui,
            "design_mockup": design_mockup,
            "camera_projection": camera_projection,
            "technical_rendering": technical_rendering,
        }

    @staticmethod
    def _build_orchestrator(
        dependencies: CompositorDependencies,
    ) -> CompositorOrchestrator:
        """Assemble the Compositor aggregate from wired dependencies."""
        return CompositorOrchestrator(dependencies)

    @property
    def scripting(self) -> ScriptingAggregate:
        """Return the injected Scripting aggregate."""
        return self._scripting

    @property
    def animator(self) -> AnimatorAggregate:
        """Return the injected Animator aggregate."""
        return self._animator

    @property
    def canvas_mapping(self) -> CanvasMappingProtocol:
        """Return the injected canvas-mapping capability."""
        return self._canvas_mapping

    @property
    def interaction_ui(self) -> InteractionUIProtocol:
        """Return the injected Interaction UI capability."""
        return self._interaction_ui

    @property
    def photoshop_ui(self) -> PhotoshopUIProtocol:
        """Return the injected Photoshop UI capability."""
        return self._photoshop_ui

    @property
    def design_mockup(self) -> DesignMockupProtocol:
        """Return the injected Design Mockup capability."""
        return self._design_mockup

    @property
    def camera_projection(self) -> CameraProjectionProtocol:
        """Return the injected Camera Projection capability."""
        return self._camera_projection

    @property
    def technical_rendering(self) -> TechnicalRenderingProtocol:
        """Return the injected Technical Rendering capability."""
        return self._technical_rendering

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

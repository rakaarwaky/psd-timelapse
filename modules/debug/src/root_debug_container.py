"""Composition root for the Debug feature.

AES505: the container wires the debug capabilities and orchestrator
together and exposes the aggregate entry point.
"""

from typing import cast

from modules.animator.src.contract_animator_protocol import IAnimatorProtocol
from modules.animator.src.root_animator_container import AnimatorContainer
from modules.compositor.src.contract_design_mockup_protocol import (
    IDesignMockupProtocol,
)
from modules.compositor.src.contract_interaction_ui_protocol import (
    IInteractionUIProtocol,
)
from modules.compositor.src.contract_photoshop_ui_protocol import (
    IPhotoshopUIProtocol,
)
from modules.debug.src.agent_debug_orchestrator import DebugOrchestrator
from modules.debug.src.capabilities_debug_composition import DebugAggregateImpl
from modules.debug.src.capabilities_debug_inspection import (
    CapabilitiesDebugInspection,
)
from modules.debug.src.contract_debug_aggregate import DebugAggregate
from modules.renderer.src.capabilities_rasterizer_adapter import (
    SoftwareRasterizerAdapter,
)
from modules.scripting.src.contract_scripting_protocol import IScriptingProtocol
from modules.scripting.src.root_scripting_container import ScriptingContainer


class DebugContainer:
    """Own the Debug feature composition and expose its aggregate entry point."""

    def __init__(
        self,
        scripting: IScriptingProtocol | None = None,
        animator: IAnimatorProtocol | None = None,
    ) -> None:
        scripting_aggregate = cast(
            IScriptingProtocol, scripting or ScriptingContainer().orchestrator
        )
        animator_aggregate = cast(
            IAnimatorProtocol, animator or AnimatorContainer().orchestrator
        )
        self._scripting = scripting_aggregate
        self._animator = animator_aggregate
        self._inspection = CapabilitiesDebugInspection(
            rasterizer=SoftwareRasterizerAdapter(),
        )
        (
            design_mockup,
            photoshop_ui,
            interaction_ui,
        ) = self._create_compositor_capabilities()
        self._design_mockup = design_mockup
        self._photoshop_ui = photoshop_ui
        self._interaction_ui = interaction_ui
        self._capability = DebugAggregateImpl(
            scripting=cast(IScriptingProtocol, scripting_aggregate),
            animator=cast(IAnimatorProtocol, animator_aggregate),
            design_mockup=design_mockup,
            photoshop_ui=photoshop_ui,
            interaction_ui=interaction_ui,
            debug_inspection=self._inspection,
        )
        self._orchestrator = self._build_orchestrator()

    @staticmethod
    def _create_compositor_capabilities() -> tuple[
        IDesignMockupProtocol, IPhotoshopUIProtocol, IInteractionUIProtocol
    ]:
        """Instantiate the three compositor capabilities the debug aggregate needs."""
        from modules.compositor.src.capabilities_design_mockup import (
            CapabilitiesDesignMockup,
        )
        from modules.compositor.src.capabilities_interaction_ui import (
            CapabilitiesInteractionUI,
        )
        from modules.compositor.src.capabilities_photoshop_ui import (
            CapabilitiesPhotoshopUI,
        )

        design_mockup = CapabilitiesDesignMockup()
        photoshop_ui = CapabilitiesPhotoshopUI()
        interaction_ui = CapabilitiesInteractionUI()
        return design_mockup, photoshop_ui, interaction_ui

    def _build_orchestrator(self) -> DebugOrchestrator:
        """Assemble the Debug aggregate from wired dependencies."""
        return DebugOrchestrator(
            capability=self._capability,
            scripting=self._scripting,
            animator=self._animator,
        )

    @property
    def scripting(self) -> IScriptingProtocol:
        """Return the injected Scripting aggregate."""
        return self._scripting

    @property
    def animator(self) -> IAnimatorProtocol:
        """Return the injected Animator aggregate."""
        return self._animator

    @property
    def inspection(self) -> CapabilitiesDebugInspection:
        """Return the visual-debug composition capability."""
        return self._inspection

    @property
    def design_mockup(self) -> IDesignMockupProtocol:
        """Return the injected Design Mockup capability."""
        return self._design_mockup

    @property
    def photoshop_ui(self) -> IPhotoshopUIProtocol:
        """Return the injected Photoshop UI capability."""
        return self._photoshop_ui

    @property
    def interaction_ui(self) -> IInteractionUIProtocol:
        """Return the injected Interaction UI capability."""
        return self._interaction_ui

    @property
    def capability(self) -> DebugAggregateImpl:
        """Return the debug composition capability."""
        return self._capability

    @property
    def orchestrator(self) -> DebugOrchestrator:
        """Return the Debug aggregate."""
        return self._orchestrator

    @property
    def debug_aggregate(self) -> DebugAggregate:
        """Return the debug aggregate entry point."""
        return self._orchestrator


def build_debug_feature(
    scripting: IScriptingProtocol | None = None,
    animator: IAnimatorProtocol | None = None,
) -> dict[str, object]:
    """Build the Debug feature graph for an application entry point."""
    container = DebugContainer(scripting=scripting, animator=animator)
    return {
        "capability": container.capability,
        "debug_orchestrator": container.orchestrator,
        "container": container,
    }


__all__ = ["DebugContainer", "build_debug_feature"]

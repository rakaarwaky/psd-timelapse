from modules.compositor.src.contract_compositor_debug_aggregate import (
    ICompositorDebugProtocol,
)
from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    ICameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    ICanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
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
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)


def test_cli_composition_root_resolves_all_injected_dependencies() -> None:
    """Boot the production root and verify every declared dependency boundary."""
    container = CompositorContainer()

    assert isinstance(container.orchestrator, CompositorAggregate)
    assert isinstance(container.scripting, ScriptingAggregate)
    assert isinstance(container.animator, AnimatorAggregate)
    assert isinstance(container.canvas_mapping, ICanvasMappingProtocol)
    assert isinstance(container.interaction_ui, IInteractionUIProtocol)
    assert isinstance(container.photoshop_ui, IPhotoshopUIProtocol)
    assert isinstance(container.design_mockup, IDesignMockupProtocol)
    assert isinstance(container.camera_projection, ICameraProjectionProtocol)
    
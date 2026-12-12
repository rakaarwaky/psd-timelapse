from modules.animator.src.contract_animator_aggregate import AnimatorAggregate
from modules.compositor.src.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.compositor.src.contract_compositor_protocol import (
    ICameraProjectionProtocol,
    ICanvasMappingProtocol,
    IDesignMockupProtocol,
    IInteractionUIProtocol,
    IPhotoshopUIProtocol,
)
from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.scripting.src.contract_scripting_aggregate import (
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

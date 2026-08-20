from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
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
    IScriptingAggregate,
)


def test_cli_composition_root_resolves_all_injected_dependencies() -> None:
    """Boot the production root and verify every declared dependency boundary."""
    container = CompositorContainer()

    assert isinstance(container.orchestrator, CompositorAggregate)
    assert isinstance(container.scripting, IScriptingAggregate)
    assert isinstance(container.animator, AnimatorAggregate)
    assert isinstance(container.canvas_mapping, CanvasMappingProtocol)
    assert isinstance(container.interaction_ui, InteractionUIProtocol)
    assert isinstance(container.photoshop_ui, PhotoshopUIProtocol)
    assert isinstance(container.design_mockup, DesignMockupProtocol)
    assert isinstance(container.camera_projection, CameraProjectionProtocol)
    assert isinstance(container.technical_rendering, TechnicalRenderingProtocol)

from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    ICameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    ICanvasMappingProtocol,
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


def test_root_dependencies_are_assignable_to_declared_contracts() -> None:
    """Ensure root-resolved implementations satisfy every injected contract."""
    container = CompositorContainer()
    scripting: ScriptingAggregate = container.scripting
    animator: AnimatorAggregate = container.animator
    canvas_mapping: ICanvasMappingProtocol = container.canvas_mapping
    interaction_ui: IInteractionUIProtocol = container.interaction_ui
    photoshop_ui: IPhotoshopUIProtocol = container.photoshop_ui
    design_mockup: IDesignMockupProtocol = container.design_mockup
    camera_projection: ICameraProjectionProtocol = container.camera_projection

    assert all(
        (
            scripting,
            animator,
            canvas_mapping,
            interaction_ui,
            photoshop_ui,
            design_mockup,
            camera_projection,
        )
    )

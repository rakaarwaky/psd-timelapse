from modules.animator.src.contract_animator_aggregate import AnimatorAggregate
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

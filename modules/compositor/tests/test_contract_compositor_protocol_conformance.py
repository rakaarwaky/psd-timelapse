from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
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


def test_root_dependencies_are_assignable_to_declared_contracts() -> None:
    """Ensure root-resolved implementations satisfy every injected contract."""
    container = CompositorContainer()
    scripting: IScriptingAggregate = container.scripting
    animator: AnimatorAggregate = container.animator
    canvas_mapping: CanvasMappingProtocol = container.canvas_mapping
    interaction_ui: InteractionUIProtocol = container.interaction_ui
    photoshop_ui: PhotoshopUIProtocol = container.photoshop_ui
    design_mockup: DesignMockupProtocol = container.design_mockup
    camera_projection: CameraProjectionProtocol = container.camera_projection
    technical_rendering: TechnicalRenderingProtocol = container.technical_rendering

    assert all(
        (
            scripting,
            animator,
            canvas_mapping,
            interaction_ui,
            photoshop_ui,
            design_mockup,
            camera_projection,
            technical_rendering,
        )
    )

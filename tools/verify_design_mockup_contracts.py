from modules.compositor.src.contracts.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.compositor.src.contracts.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.compositor.src.contracts.contract_design_mockup_protocol import (
    DesignMockupProtocol,
)
from modules.compositor.src.contracts.contract_interaction_ui_protocol import (
    InteractionUIProtocol,
)
from modules.compositor.src.contracts.contract_photoshop_ui_protocol import (
    PhotoshopUIProtocol,
)
from modules.compositor.src.contracts.contract_technical_rendering_protocol import (
    TechnicalRenderingProtocol,
)

from modules.compositor.src.capabilities_camera_projection import (
    CameraProjectionCapability,
)
from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.compositor.src.capabilities_interaction_ui import (
    SceneInteractionOverlayBuilder,
)
from modules.compositor.src.capabilities_photoshop_ui import compose_photoshop_ui_frame
from modules.compositor.src.capabilities_technical_rendering import (
    ModernGLSceneRenderer,
)
from modules.compositor.src.root_compositor_container import build_compositor_feature

capabilities = build_compositor_feature()["capabilities"]
expected = {
    "canvas_mapping": CanvasMapping,
    "interaction_ui": SceneInteractionOverlayBuilder,
    "photoshop_ui": compose_photoshop_ui_frame,
    "design_mockup": DesignMockupBuilder,
    "camera_projection": CameraProjectionCapability,
    "technical_rendering": ModernGLSceneRenderer,
}
assert capabilities == expected
assert all(protocol is not None for protocol in (
    CameraProjectionProtocol,
    CanvasMappingProtocol,
    DesignMockupProtocol,
    InteractionUIProtocol,
    PhotoshopUIProtocol,
    TechnicalRenderingProtocol,
))
print("design_mockup_contracts_ok")

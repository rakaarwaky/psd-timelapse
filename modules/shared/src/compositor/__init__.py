"""Shared compositor taxonomy and contract modules."""

from modules.shared.src.common.taxonomy_common_vo import BlendMode
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.shared.src.compositor.contract_compositor_debug_protocol import (
    CompositorDebugProtocol,
)
from modules.shared.src.compositor.contract_compositor_protocol import (
    CompositorCapabilitySeamProtocol,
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
from modules.shared.src.compositor.taxonomy_compositor_error import (
    CameraProjectionError,
    CompositorError,
    FrameCompositionError,
    MockupLayerError,
    PhotoshopUiAssetError,
    RunReservationError,
    SceneAssemblyError,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    BorderValue,
    CameraKeyframe,
    CameraMotion,
    CameraState,
    CanvasMapping,
    CanvasRect,
    ColorTuple,
    CompositedSceneVO,
    CompositorOperationVO,
    CompositorRequestVO,
    CompositorResponseVO,
    CursorStyle,
    CursorTrailPoint,
    FrameBuffer,
    LayerCount,
    LayerName,
    LayerOpacity,
    LayerPosition,
    OverlayAnchor,
    OverlayContent,
    OverlayType,
    RenderPass,
    Rotation3,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    ScreenSpaceTransform,
    Vector3,
)

__all__ = [
    "BlendMode",
    "BorderValue",
    "CameraKeyframe",
    "CameraMotion",
    "CameraProjectionError",
    "CameraProjectionProtocol",
    "CameraState",
    "CanvasMapping",
    "CanvasMappingProtocol",
    "CanvasRect",
    "ColorTuple",
    "CompositedSceneVO",
    "CompositorAggregate",
    "CompositorCapabilitySeamProtocol",
    "CompositorDebugProtocol",
    "CompositorError",
    "CompositorOperationVO",
    "CompositorRequestVO",
    "CompositorResponseVO",
    "CursorStyle",
    "CursorTrailPoint",
    "DesignMockupProtocol",
    "FrameBuffer",
    "FrameCompositionError",
    "InteractionUIProtocol",
    "LayerCount",
    "LayerName",
    "LayerOpacity",
    "LayerPosition",
    "MockupLayerError",
    "OverlayAnchor",
    "OverlayContent",
    "OverlayType",
    "PhotoshopUIProtocol",
    "PhotoshopUiAssetError",
    "RenderPass",
    "Rotation3",
    "RunReservationError",
    "Scale3",
    "SceneAssemblyError",
    "SceneFrame",
    "SceneLayer",
    "SceneLayerKind",
    "SceneTransform",
    "ScreenSpaceTransform",
    "Vector3",
]

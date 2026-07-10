"""
Module: shared.compositor

Purpose:
    Shared types for the compositor feature (events, layer, UI, visual types, contracts).
"""

from .taxonomy_compositor_event import (
    CompositingStartedEvent,
    FrameCompositedEvent,
    BlendModeAppliedEvent,
    CursorOverlayAddedEvent,
    CompositingCompletedEvent,
    CompositingFailedEvent,
)
from .taxonomy_compositor_layer_vo import (
    LayerName,
    LayerCount,
    LayerPosition,
    LayerOpacity,
    LayerVisibility,
    LayerConfig,
)
from .taxonomy_compositor_layer_entity import VisualHierarchy, VisualLayer
from .taxonomy_compositor_ui_vo import (
    CursorStyle,
    CursorTrailPoint,
    OverlayType,
    OverlayAnchor,
    ColorTuple,
    OverlayContent,
    CursorConfig,
    TrailConfig,
    OverlayConfig,
)
from .taxonomy_compositor_ui_entity import (
    CursorEntity,
    UIOverlayEntity,
    OverlayStack,
)
from .taxonomy_compositor_visual_vo import (
    BlendMode,
    BorderValue,
    ImageData,
    RenderPass,
    ResolutionManager,
    MotionBlur,
    StaticOverlay,
    UITheme,
    VisibilityStateValue,
    ZOrder,
)
from .contract_compositor_protocol import *
from .contract_compositor_adapter_ports import *
from .contract_ui_overlay_port import *
from .contract_reveal_mask_port import *
from .contract_draw_cursor_ui_port import *
from .contract_draw_cursor_icon_port import *
from .contract_brush_cursor_pos_port import *
from .contract_image_processor_port import *
from .contract_image_processing_adapter_port import *

__all__ = [
    # Events
    "CompositingStartedEvent",
    "FrameCompositedEvent",
    "BlendModeAppliedEvent",
    "CursorOverlayAddedEvent",
    "CompositingCompletedEvent",
    "CompositingFailedEvent",
    # Layer VOs
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
    # Layer Entities
    "VisualHierarchy",
    "VisualLayer",
    # UI VOs
    "CursorStyle",
    "CursorTrailPoint",
    "OverlayType",
    "OverlayAnchor",
    "ColorTuple",
    "OverlayContent",
    "CursorConfig",
    "TrailConfig",
    "OverlayConfig",
    # UI Entities
    "CursorEntity",
    "UIOverlayEntity",
    "OverlayStack",
    # Visual VOs
    "BlendMode",
    "BorderValue",
    "ImageData",
    "RenderPass",
    "ResolutionManager",
    "MotionBlur",
    "StaticOverlay",
    "UITheme",
    "VisibilityStateValue",
    "ZOrder",
]

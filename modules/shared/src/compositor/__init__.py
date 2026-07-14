"""
Module: shared.compositor

Purpose:
    Shared types for the compositor feature (events, layer, UI, visual types, contracts).
"""

from .taxonomy_compositor_event import CompositingStartedEvent, FrameCompositedEvent, BlendModeAppliedEvent, CursorOverlayAddedEvent, CompositingCompletedEvent, CompositingFailedEvent
from .taxonomy_compositor_layer_vo import LayerName, LayerCount, LayerPosition, LayerOpacity, LayerVisibility, LayerConfig
from .taxonomy_compositor_layer_entity import VisualHierarchy, VisualLayer
from .taxonomy_compositor_ui_vo import CursorStyle, CursorTrailPoint, OverlayType, OverlayAnchor, ColorTuple, OverlayContent, CursorConfig, TrailConfig, OverlayConfig
from .taxonomy_compositor_ui_entity import CursorEntity, UIOverlayEntity, OverlayStack
from .taxonomy_compositor_visual_vo import BlendMode, BorderValue, ImageData, RenderPass, ResolutionManager, MotionBlur, StaticOverlay, UITheme, VisibilityStateValue, ZOrder
from .contract_compositor_protocol import Compositor, CompositorAgent
from .contract_compositor_adapter_port import CompositorAdapterPort, CompositorPort, CursorOverlayPort, ImageProcessingPort, LayerCompositorPort, UIRendererPort
from .contract_ui_overlay_port import UIOverlayProtocol
from .contract_reveal_mask_port import RevealMaskFn
from .contract_draw_cursor_ui_port import DrawCursorUIFn
from .contract_draw_cursor_icon_port import DrawCursorIconFn
from .contract_brush_cursor_pos_port import BrushCursorPosFn
from .contract_image_processor_port import ImageProcessorProtocol
from .contract_image_processing_adapter_port import ImageProcessingAdapterProtocol
from .contract_mask_generator_port import MaskGeneratorProtocol
from .contract_path_generator_port import PathGeneratorProtocol
from .contract_camera_viewport_port import CameraLike, ViewportLike
from .contract_compositing_backend_port import CompositingBackend

__all__ = [
    "CompositingStartedEvent",
    "FrameCompositedEvent",
    "BlendModeAppliedEvent",
    "CursorOverlayAddedEvent",
    "CompositingCompletedEvent",
    "CompositingFailedEvent",
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
    "VisualHierarchy",
    "VisualLayer",
    "CursorStyle",
    "CursorTrailPoint",
    "OverlayType",
    "OverlayAnchor",
    "ColorTuple",
    "OverlayContent",
    "CursorConfig",
    "TrailConfig",
    "OverlayConfig",
    "CursorEntity",
    "UIOverlayEntity",
    "OverlayStack",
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
    "Compositor",
    "CompositorAgent",
    "CompositorAdapterPort",
    "CompositorPort",
    "CursorOverlayPort",
    "ImageProcessingPort",
    "LayerCompositorPort",
    "UIRendererPort",
    "UIOverlayProtocol",
    "RevealMaskFn",
    "DrawCursorUIFn",
    "DrawCursorIconFn",
    "BrushCursorPosFn",
    "ImageProcessorProtocol",
    "ImageProcessingAdapterProtocol",
    "MaskGeneratorProtocol",
    "PathGeneratorProtocol",
    "CameraLike",
    "ViewportLike",
    "CompositingBackend",
]

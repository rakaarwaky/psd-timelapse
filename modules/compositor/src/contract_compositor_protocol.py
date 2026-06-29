"""
Module: _03_compositor/compositor_protocol.py

Tujuan:
    Contract Definition untuk Compositor: Manipulasi layer gambar, transformasi spasial, dan blending (Compositor).

Masalah:
    Dibutuhkan pemisahan antara definisi interface dan implementasi logic.

Solusi:
    Mendefinisikan protokol (interface) yang harus dipatuhi oleh layanan dalam sub-modul Compositor.
"""

from __future__ import annotations

from types import SimpleNamespace

# Taxonomy Imports - Shared Value Objects
from src.core._01_taxonomy._01_value_objects._00_primitives.geometry import (
    CompositionOrder,
    ZIndex,
    ZLayer,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identifiers import (
    LayerId,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.reporting import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ModuleValidationReport,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    Err,
    Ok,
    ResultBox,
    Validation,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.visual import (
    MAGIC_720,
    MAGIC_1080,
)
from src.core._01_taxonomy._01_value_objects._01_geometry import (
    Alignment,
    Angle,
    LayoutDirection,
    PixelDimension,
    Rect2D,
    Scale2D,
    Size,
    Speed,
    Vector2,
    Vector2D,
)
from src.core._01_taxonomy._01_value_objects._01_geometry.rect_value import (
    BaseRect,
)
from src.core._01_taxonomy._01_value_objects._01_geometry.transform import (
    Transform2D,
)
from src.core._01_taxonomy._01_value_objects._02_visual import (
    Color,
    ColorTuple,
    CompositingPlan,
    FrameBuffer,
    LayerStack,
    Opacity,
    RenderPass,
    RenderPassType,
    Resolution,
)
from src.core._01_taxonomy._01_value_objects._02_visual.blend_mode import (
    BlendMode,
)
from src.core._01_taxonomy._01_value_objects._02_visual.blend_mode_value import (
    HALF_LUMINOSITY,
    BlendOperator,
)
from src.core._01_taxonomy._01_value_objects._02_visual.border_value import (
    Border,
)
from src.core._01_taxonomy._01_value_objects._02_visual.brush_tool_value import (
    BrushTool,
)
from src.core._01_taxonomy._01_value_objects._02_visual.brush_type import (
    BrushType,
)
from src.core._01_taxonomy._01_value_objects._02_visual.color_mode import (
    ColorMode,
)
from src.core._01_taxonomy._01_value_objects._02_visual.cursor_state_value import (
    CursorState,
)
from src.core._01_taxonomy._01_value_objects._02_visual.cursor_style_value import (
    CursorStyle,
)
from src.core._01_taxonomy._01_value_objects._02_visual.image_data import (
    ImageData,
)
from src.core._01_taxonomy._01_value_objects._02_visual.mask import (
    Mask,
    MaskType,
)
from src.core._01_taxonomy._01_value_objects._02_visual.mask_definition import (
    MaskDefinition,
)
from src.core._01_taxonomy._01_value_objects._02_visual.motion_blur import (
    MotionBlurSystem,
)
from src.core._01_taxonomy._01_value_objects._02_visual.resolution_manager import (
    ResolutionManager,
)
from src.core._01_taxonomy._01_value_objects._02_visual.reveal_mask import (
    BaseRevealMask,
    RevealMask,
    VisualRevealStyle,
)
from src.core._01_taxonomy._01_value_objects._02_visual.static_overlay import (
    HUDComponent,
    StaticHUD,
    VisualOverlay,
)
from src.core._01_taxonomy._01_value_objects._02_visual.ui_theme import (
    OverlayMode,
    UITheme,
)
from src.core._01_taxonomy._01_value_objects._02_visual.visual_assembly import (
    CompositingLayer,
)
from src.core._01_taxonomy._01_value_objects._02_visual.z_order import (
    ZOrderManager,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.anchor import (
    Anchor,
    AnchorStrategy,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.anchor_data import (
    BaseAnchorPoint,
    BaseFocusAnchor,
    FocusAnchorData,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.compositor_value import (
    CompositeFrame,
    CompositeLayer,
    LayerType,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.coordinate import (
    SpatialCoordinate,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.coordinate_space import (
    CoordinateSpace,
    TransformMatrix,
    TransformType,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.dpi import (
    DotsPerInch,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.grid import (
    Grid,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.resolution_context import (
    ContextLockedResolution as SpatialContextLockedResolution,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    BoundingBox,
    SpatialDimension,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.viewport import (
    Viewport as ViewportVO,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.duration import (
    Duration,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_curve_value import (
    EasingCurve,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.easing_type import (
    EasingType,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.frame_rate import (
    FrameRate,
)
from src.core._01_taxonomy._01_value_objects._04_temporal.sequencing_strategy import (
    SequencingStrategy,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.layer_classification import (
    LayerClassification,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.mask_sample import (
    MaskSample,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.mask_types import (
    NarrativeMaskType,
    RevealStrategy,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.pre_production_types import (
    BaseLayerTransition,
)
from src.core._01_taxonomy._01_value_objects._06_narrative.transition_value import (
    LayerTransition,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.compositor_manifest_value import (
    CompositorManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.layer_manifest_value import (
    LayerManifest,
)
from src.core._01_taxonomy._01_value_objects._07_manifest.render_manifest_value import (
    RenderLayerManifest,
)
from src.core._01_taxonomy._01_value_objects._08_mechanics.layer_analysis import (
    LayerAnalysis,
)
from src.core._01_taxonomy._01_value_objects._09_animation.brush_cursor_data import (
    BrushCursorData,
)
from src.core._01_taxonomy._01_value_objects._09_animation.render_state_value import (
    RenderState,
)
from src.core._01_taxonomy._01_value_objects._09_animation.timeline_action import (
    TimelineAction,
)
from src.core._01_taxonomy._01_value_objects._10_config.compositor_config import (
    CompositorConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.layer_render_config import (
    LayerRenderConfig,
)
from src.core._01_taxonomy._01_value_objects._10_config.viewport_config import (
    ViewportConfig,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.cached_layer_value import (
    CachedLayer,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.compositor_constants import (
    CHECK_DEPENDENCIES,
    CHECK_EXPORTS,
    CHECK_INPUTS,
    CHECK_MANIFEST,
    CHECK_NOT_IMPLEMENTED,
    CHECK_OUTPUTS,
    COMPOSITOR_MODULE_NAME,
    CURSOR_VISIBILITY_THRESHOLD,
    DEFAULT_FEATHER_RADIUS,
    MIN_IMAGE_HEIGHT,
    MIN_IMAGE_WIDTH,
    RGBA_CHANNELS,
    SUBPIXEL_PRECISION_THRESHOLD,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.compositor_dependencies import (
    CompositorDependencies,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.layer_order import (
    RevealCategory,
    RevealEntry,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.pipeline_data import (
    CompositionPipelineConfig,
    PipelinePortStatus,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.reveal_state import (
    FrameComposite,
    LayerRevealState,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.viewport_data import (
    ViewportFrame,
    ViewportSequence,
)
from src.core._01_taxonomy._02_entities._01_identity.persistent_identity import (
    BasePersistentIdentity,
    IdentityMetadata,
    PersistentIdentity,
)
from src.core._01_taxonomy._02_entities._02_asset._base import (
    AssetEntityBase,
)
from src.core._01_taxonomy._02_entities._02_asset.document import (
    DocumentEntityBase,
)
from src.core._01_taxonomy._02_entities._03_layer._base import (
    LayerEntityBase,
)
from src.core._01_taxonomy._02_entities._03_layer.entity import (
    LayerEntity,
)
from src.core._01_taxonomy._02_entities._03_layer.visual_hierarchy import (
    BaseComposition,
    VisualHierarchy,
)
from src.core._01_taxonomy._02_entities._03_layer.visual_layer import (
    VisualLayer,
)
from src.core._01_taxonomy._02_entities._04_camera import CameraEntity
from src.core._01_taxonomy._02_entities._05_brush import (
    AnimationConcern,
    BrushCursorEntity,
    BrushCursorEntityBase,
    CursorEntity,
    DragConcern,
    DragCursorEntity,
    HistoryConcern,
    MovementConcern,
    PaintConcern,
)
from src.core._01_taxonomy._02_entities._05_brush.reveal_mask import (
    MaskData,
)
from src.core._01_taxonomy._02_entities._05_brush.reveal_mask_entity import (
    BrushActiveRevealMask as ActiveRevealMask,
)
from src.core._01_taxonomy._02_entities._06_animator.entity import (
    AnimatorEntity,
)
from src.core._01_taxonomy._02_entities._06_animator.layer_anim_state import (
    LayerAnimState,
)
from src.core._01_taxonomy._03_aggregates._00_world import (
    WorldAggregate as WorldEntity,
)
from src.core._01_taxonomy._03_aggregates._02_timeline.aggregate import (
    TimelineAggregate,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositing_backend import (
    CompositingBackend,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.compositor_port import (
    CompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.coordinate_mapper_port import (
    CoordinateMapperPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.image_processing_port import (
    ImageProcessingPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.layer_compositor_port import (
    LayerCompositorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.mask_generator_port import (
    MaskGeneratorPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.graphics.renderer_port import (
    RendererPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.media.video_port import (
    VideoPort,
)
from src.core._01_taxonomy._05_contracts._01_ports.primary.frame_output_port import (
    FrameData,
)
from src.core._01_taxonomy._05_contracts._01_ports.storage.asset_provider_port import (
    AssetProviderPort,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_animator import (
    Animator as AnimationController,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_compositor import (
    Compositor,
)
from src.core._01_taxonomy._05_contracts._02_agents.agent_compositor import (
    CompositorAgent as CompositorProtocolContract,
)
from src.core._01_taxonomy._05_contracts._03_protocols.brush_cursor_pos_fn import (
    BrushCursorPosFn,
)
from src.core._01_taxonomy._05_contracts._03_protocols.brush_tool_factory_protocol import (
    BrushToolFactoryProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.draw_cursor_ui_fn import (
    DrawCursorUIFn,
)
from src.core._01_taxonomy._05_contracts._03_protocols.image_processor_protocol import (
    ImageProcessorProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.mask_generator_protocol import (
    MaskGeneratorProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.path_generator_protocol import (
    PathGeneratorProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.reveal_mask_fn import (
    RevealMaskFn,
)
from src.core._01_taxonomy._05_contracts._04_specs.Spec_CinematicMotionBlur import (
    PolicyCinematicMotionBlur,
)
from src.core._01_taxonomy._06_contexts.Context_StaticHUD import (
    ContextStaticHUD,
)
from src.core._01_taxonomy._06_contexts.Context_ZComposition import (
    ContextZComposition,
)
from src.core._02_capabilities._03_compositor._99_ops.blend_mode_ops import (
    blend_to_dict,
    get_blend_category,
    get_blend_formula,
    is_commutative,
)
from src.core._02_capabilities._03_compositor._99_ops.path_math_ops import (
    calculate_bounds,
    calculate_distance,
    calculate_path_length_approx,
    get_centroid,
    interpolate_points,
)
from src.core._02_capabilities._03_compositor._99_ops.rect_ops import (
    rect,
)

# Shims & Compatibility
CompositeViewportEntity = VisualLayer
ViewportEntity = VisualLayer
AnimatorController = AnimatorEntity
ContextLockedResolution = SpatialContextLockedResolution
RevealMaskEntity = ActiveRevealMask
SpatialDotsPerInch = DotsPerInch
SpatialResolutionManager = ResolutionManager
Viewport = ViewportVO


# Compatibility shims - Object Factory Pattern (Capability Classless Guardrail)
def create_brush_cursor_compat(base: BrushCursorEntityBase) -> SimpleNamespace:
    """Compatibility shim factory for BrushCursorEntity."""
    return SimpleNamespace(base=base)


def create_drag_cursor_compat(layer_id: str) -> SimpleNamespace:
    """Compatibility shim factory for DragCursorEntity."""
    return SimpleNamespace(layer_id=layer_id)


BrushCursorEntityCompat = create_brush_cursor_compat
DragCursorEntityCompat = create_drag_cursor_compat


# RenderConcern - SimpleNamespace constants
RenderConcern = SimpleNamespace(RENDER="render", COMPOSITE="composite", LAYER="layer")


# StateConcern - SimpleNamespace extension of BrushStateConcern
StateConcern = SimpleNamespace(
    # Extend from BrushStateConcern behaviors
    ACTIVE="active",
    INACTIVE="inactive",
    HOVER="hover",
)


# TransformConcern - SimpleNamespace constants
TransformConcern = SimpleNamespace(
    TRANSLATE="translate", ROTATE="rotate", SCALE="scale", SKEW="skew"
)


TAXONOMY_STATUS = {
    "AnimationController": "RESERVED",
    "BrushCursorPosFn": "RESERVED",
    "BrushToolFactoryProtocol": "RESERVED",
    "DrawCursorUIFn": "RESERVED",
    "ImageProcessorProtocol": "ACTIVE",
    "LayerAnimState": "ACTIVE",
    "MaskGeneratorProtocol": "RESERVED",
    "PathGeneratorProtocol": "RESERVED",
    "RevealMaskFn": "RESERVED",
    "RGBA_CHANNELS": "ACTIVE",
    "CONSTANT_0_5": "ACTIVE",
    "CompositionPipelineConfig": "RESERVED",
    "PipelinePortStatus": "RESERVED",
    "ResultBox": "ACTIVE",
    "Validation": "ACTIVE",
    "Ok": "ACTIVE",
    "Err": "ACTIVE",
    "CompositorAgent": "ACTIVE",
    "CompositorPort": "ACTIVE",
    "CompositorProtocol": "ACTIVE",
    "CompositorConfig": "RESERVED",
    "CompositingBackend": "RESERVED",
    "ViewportConfig": "RESERVED",
    "SpatialContextLockedResolution": "RESERVED",
    "CachedLayer": "RESERVED",
    "LayerAnalysis": "RESERVED",
    "LayerClassification": "RESERVED",
    "LayerTransition": "RESERVED",
    "RevealCategory": "RESERVED",
    "RevealEntry": "RESERVED",
    "RevealMask": "RESERVED",
    "ActiveRevealMask": "RESERVED",
    "MaskData": "RESERVED",
    "MaskSample": "RESERVED",
    "NarrativeMaskType": "RESERVED",
    "BasePersistentIdentity": "RESERVED",
    "BaseLayerTransition": "RESERVED",
    "RevealStrategy": "RESERVED",
    "CompositorManifest": "RESERVED",
    "LayerManifest": "RESERVED",
    "BaseComposition": "RESERVED",
    "VisualHierarchy": "RESERVED",
    "VisualLayer": "RESERVED",
    "BrushCursorEntityBase": "RESERVED",
    "AnimationConcern": "RESERVED",
    "AssetEntityBase": "RESERVED",
    "RenderState": "RESERVED",
    "LayerRenderConfig": "RESERVED",
    "CURSOR_VISIBILITY_THRESHOLD": "RESERVED",
    "HALF_LUMINOSITY": "ACTIVE",
    "BlendOperator": "RESERVED",
    "Border": "RESERVED",
    "BrushCursorData": "RESERVED",
    "BrushTool": "RESERVED",
    "COMPOSITOR_MODULE_NAME": "RESERVED",
    "CompositorDependencies": "RESERVED",
    "ColorMode": "RESERVED",
    "ColorTuple": "RESERVED",
    "MotionBlurSystem": "RESERVED",
    "ResolutionManager": "RESERVED",
    "CompositingPlan": "RESERVED",
    "FrameBuffer": "RESERVED",
    "LayerStack": "RESERVED",
    "RenderPass": "RESERVED",
    "RenderPassType": "RESERVED",
    "HUDComponent": "RESERVED",
    "StaticHUD": "RESERVED",
    "VisualOverlay": "RESERVED",
    "UITheme": "RESERVED",
    "CompositingLayer": "RESERVED",
    "ZOrderManager": "RESERVED",
    "ContextStaticHUD": "RESERVED",
    "ContextZComposition": "RESERVED",
    "PolicyCinematicMotionBlur": "RESERVED",
    "ContextLockedResolution": "RESERVED",
    "FrameData": "RESERVED",
    "BaseRect": "ACTIVE",
    "EasingCurve": "RESERVED",
    "SequencingStrategy": "RESERVED",
    "TimelineAction": "RESERVED",
    "BoundingBox": "RESERVED",
    "SpatialDimension": "RESERVED",
}

TAXONOMY_STATUS_REASON = {
    "AnimationController": "Required for future animator integration.",
    "BrushCursorPosFn": "Required for future brush interaction logic.",
    "BrushToolFactoryProtocol": "Required for extensible brush tools.",
    "DrawCursorUIFn": "Required for custom UI cursor rendering.",
    "ImageProcessorProtocol": "Currently used extensively across Compositor and Animator capabilities.",
    "LayerAnimState": "Currently used in Animator capability for animation state tracking.",
    "MaskGeneratorProtocol": "Required for generative compositing masks.",
    "PathGeneratorProtocol": "Required for vector/procedural pathing.",
    "RGBA_CHANNELS": "Internal color logic configuration.",
    "RevealMaskFn": "Required for advanced reveal logic.",
    "HALF_LUMINOSITY": "Internal blend mode constant.",
    "BlendOperator": "Required for future blend operator extensions.",
    "Border": "Required for future border rendering.",
    "ColorMode": "Required for future color mode switching.",
    "ColorTuple": "Required for future color tuple operations.",
    "MotionBlurSystem": "Required for future motion blur effects.",
    "ResolutionManager": "Required for future resolution management.",
    "CompositingPlan": "Required for future compositing plan tracking.",
    "FrameBuffer": "Required for future frame buffer operations.",
    "LayerStack": "Required for future layer stack management.",
    "RenderPass": "Required for future render pass definitions.",
    "RenderPassType": "Required for future render pass type discrimination.",
    "HUDComponent": "Required for future HUD component rendering.",
    "StaticHUD": "Required for future static HUD display.",
    "VisualOverlay": "Required for future visual overlay effects.",
    "UITheme": "Required for future UI theme configuration.",
    "CompositingLayer": "Required for future compositing layer operations.",
    "ZOrderManager": "Required for future Z-order management.",
    "ContextStaticHUD": "Required for future static HUD context.",
    "ContextZComposition": "Required for future Z-composition context.",
    "PolicyCinematicMotionBlur": "Required for future cinematic motion blur policy.",
    "ContextLockedResolution": "Required for future locked resolution context.",
    "FrameData": "Required for future frame data tracking.",
    "BaseRect": "Base class for rectangle implementations.",
    "EasingCurve": "Required for future easing curve definitions.",
    "SequencingStrategy": "Required for future sequencing strategies.",
    "TimelineAction": "Required for future timeline action definitions.",
    "BoundingBox": "Required for future bounding box calculations.",
    "SpatialDimension": "Required for future spatial dimension tracking.",
}


def CompositorProtocol(*args, **kwargs):
    """Classless compatibility factory for protocol namespace."""
    _obj = SimpleNamespace(_capability_name="CompositorProtocol")

    _obj.contract = CompositorProtocolContract

    # Add validate_exports for runtime checking
    def validate_exports():
        """Validate if all active symbols are properly linked."""
        checks: dict[str, str] = {}
        errors: list[str] = []
        for symbol, status in TAXONOMY_STATUS.items():
            if status == "ACTIVE":
                checks[symbol] = STATUS_OK if symbol in globals() else STATUS_MISSING
                if checks[symbol] == STATUS_MISSING:
                    errors.append(f"Missing active symbol: {symbol}")

        if errors:
            return ModuleValidationReport.failed(
                module_name="CompositorProtocol",
                errors=errors,
                checks=checks,
            )

        return ModuleValidationReport.passed(
            module_name="CompositorProtocol",
            checks=checks,
        )

    _obj.validate_exports = validate_exports
    return _obj


# Functional export for backward compatibility
def validate_exports():
    """Module-level validation export."""
    return CompositorProtocol().validate_exports()


__all__ = [
    # Infrastructure
    "MaskGeneratorPort",
    "RendererPort",
    "CompositorProtocol",
    "validate_exports",
    # Reporting
    "ModuleValidationReport",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "STATUS_OK",
    "ResultBox",
    "Validation",
    "Ok",
    "Err",
    "CHECK_DEPENDENCIES",
    "CHECK_EXPORTS",
    "CHECK_INPUTS",
    "CHECK_MANIFEST",
    "CHECK_NOT_IMPLEMENTED",
    "CHECK_OUTPUTS",
    "CompositionPipelineConfig",
    "PipelinePortStatus",
    "COMPOSITOR_MODULE_NAME",
    "CompositingBackend",
    "CompositorManifest",
    "CompositorDependencies",
    "CompositorConfig",
    "CachedLayer",
    "LayerAnalysis",
    "LayerClassification",
    "LayerTransition",
    "RevealCategory",
    "RevealEntry",
    "RevealMask",
    "ActiveRevealMask",
    "AnimationConcern",
    "AssetEntityBase",
    "MaskData",
    "MaskSample",
    "NarrativeMaskType",
    "BasePersistentIdentity",
    "BaseLayerTransition",
    "RevealStrategy",
    "LayerManifest",
    "BaseComposition",
    "VisualHierarchy",
    "VisualLayer",
    "BrushCursorEntityBase",
    "LayerRenderConfig",
    "CURSOR_VISIBILITY_THRESHOLD",
    "DEFAULT_FEATHER_RADIUS",
    "MIN_IMAGE_HEIGHT",
    "MIN_IMAGE_WIDTH",
    "RGBA_CHANNELS",
    "SUBPIXEL_PRECISION_THRESHOLD",
    # Visual
    "BlendMode",
    "Color",
    "ColorTuple",
    "Opacity",
    "Rect2D",
    "RenderPass",
    "RenderPassType",
    "Resolution",
    "ViewportVO",
    "CompositingPlan",
    "FrameBuffer",
    "LayerStack",
    "ImageData",
    "blend_to_dict",
    "get_blend_category",
    "get_blend_formula",
    "is_commutative",
    "BlendOperator",
    "HALF_LUMINOSITY",
    "Border",
    "ZOrderManager",
    "RenderState",
    "BrushCursorData",
    "BrushTool",
    "BrushType",
    "ColorMode",
    "CursorState",
    "CursorStyle",
    "ImageData",
    "Mask",
    "MaskType",
    "MaskDefinition",
    "MotionBlurSystem",
    "ResolutionManager",
    "MAGIC_720",
    "MAGIC_1080",
    "BaseRevealMask",
    "DotsPerInch",
    "VisualRevealStyle",
    "HUDComponent",
    "StaticHUD",
    "VisualOverlay",
    "UITheme",
    "OverlayMode",
    "CompositingLayer",
    "ContextStaticHUD",
    "ContextZComposition",
    "PolicyCinematicMotionBlur",
    "Compositor",
    "AnimationController",
    "LayerAnimState",
    "FrameData",
    # Geometry
    "Alignment",
    "Angle",
    "PixelDimension",
    "Rect2D",
    "BaseRect",
    "FrameRate",
    "SequencingStrategy",
    "EasingCurve",
    "Duration",
    "EasingType",
    "LayoutDirection",
    "TimelineAction",
    "TimelineAggregate",
    "rect",
    "Scale2D",
    "Size",
    "Speed",
    "Vector2",
    "Vector2D",
    "SpatialDimension",
    "Speed",
    # Spatial
    "Anchor",
    "AnchorStrategy",
    "BaseAnchorPoint",
    "BaseFocusAnchor",
    "FocusAnchorData",
    "CompositeFrame",
    "CompositeLayer",
    "LayerType",
    "SpatialCoordinate",
    "CoordinateSpace",
    "Transform2D",
    "TransformMatrix",
    "TransformType",
    "Grid",
    "calculate_bounds",
    "calculate_distance",
    "calculate_path_length_approx",
    "get_centroid",
    "interpolate_points",
    "BoundingBox",
    "SpatialDimension",
    "SpatialContextLockedResolution",
    "ViewportConfig",
    "ViewportFrame",
    "ViewportSequence",
    "ViewportEntity",
    "LayerId",
    "ZIndex",
    "ZLayer",
    "CompositionOrder",
    # Entities
    "WorldEntity",
    "CameraEntity",
    "LayerEntity",
    "DocumentEntityBase",
    "LayerEntityBase",
    "PersistentIdentity",
    "IdentityMetadata",
    "RenderLayerManifest",
    "DragConcern",
    "HistoryConcern",
    "MovementConcern",
    "PaintConcern",
    "BrushCursorEntity",
    "DragCursorEntity",
    "CursorEntity",
    "CompositeViewportEntity",
    "AnimatorEntity",
    # Ports
    "CompositorPort",
    "CoordinateMapperPort",
    "AssetProviderPort",
    "BrushCursorEntityCompat",
    "DragCursorEntityCompat",
    "RenderConcern",
    "StateConcern",
    "TransformConcern",
    "ImageProcessingPort",
    "LayerCompositorPort",
    "Viewport",
    # Protocols
    "BrushCursorPosFn",
    "BrushToolFactoryProtocol",
    "DrawCursorUIFn",
    "MaskGeneratorProtocol",
    "PathGeneratorProtocol",
    "RevealMaskFn",
    "ImageProcessorProtocol",
    "VideoPort",
    # Local Modules
    "ContextLockedResolution",
    "FrameComposite",
    "LayerRevealState",
    "RevealMaskEntity",
    "SpatialDotsPerInch",
    "SpatialResolutionManager",
]

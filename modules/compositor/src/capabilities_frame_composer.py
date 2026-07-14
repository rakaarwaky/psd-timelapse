"""
Module: compose_frame.py

Tujuan:
    Layer stack + animation state + frame number → Complete composited frame

Masalah:
    Per-frame composition requires coordinating layer visibility, transforms, effects, and blending

Solusi:
    Composes a single complete frame: evaluates visibility → applies transforms → blends layers → adds cursor → outputs buffer
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Dict, List, Optional

from src.core._01_taxonomy._05_contracts._03_protocols import (
    BrushCursorPosFn,
    DrawCursorUIFn,
    RevealMaskFn,
)
from src.core._02_capabilities._03_compositor._09_compose.safe_paste import safe_paste
from src.core._02_capabilities._03_compositor._10_services.layer_service import LayerRetrievalService

from ..compositor_protocol import (
    # Blend & Visual
    BlendMode,
    CompositingBackend,
    CompositingLayer,
    ImageProcessingPort,
    RenderState,
    # Core composition
    CompositingPlan,
    CompositorManifest,
    FrameBuffer,
    LayerEntity,
    LayerManifest,
    LayerRenderConfig,
    Resolution,
    TimelineAction,
    ZOrderManager,
)


def _get_blend_category(mode: BlendMode) -> str:
    """Group blend modes by their primary visual effect."""
    if mode in (BlendMode.DARKEN, BlendMode.MULTIPLY, BlendMode.COLOR_BURN, BlendMode.LINEAR_BURN):
        return "Darken"
    if mode in (BlendMode.LIGHTEN, BlendMode.SCREEN, BlendMode.COLOR_DODGE, BlendMode.LINEAR_DODGE, BlendMode.ADD):
        return "Lighten"
    if mode in (BlendMode.OVERLAY, BlendMode.SOFT_LIGHT, BlendMode.HARD_LIGHT, BlendMode.VIVID_LIGHT, BlendMode.LINEAR_LIGHT, BlendMode.PIN_LIGHT, BlendMode.HARD_MIX):
        return "Contrast"
    if mode in (BlendMode.DIFFERENCE, BlendMode.EXCLUSION, BlendMode.SUBTRACT, BlendMode.DIVIDE):
        return "Inversion"
    if mode in (BlendMode.HUE, BlendMode.SATURATION, BlendMode.COLOR, BlendMode.LUMINOSITY):
        return "Component"
    return "Normal"


def compose_frame(
    layers: List[LayerEntity],
    frame_index: int,
    resolution: Resolution,
    timeline_actions: Optional[List[TimelineAction]] = None,
    compositing_backend: Optional[CompositingBackend] = None,
) -> FrameBuffer:
    """
    Compose a single frame from layers.

    Sorts layers by z-order, applies blend modes and transforms,
    handles masking, and produces a FrameBuffer output.

    Args:
        layers: All layers in the scene.
        frame_index: Current frame index.
        resolution: Output resolution.
        timeline_actions: Active animation actions at this frame.
        compositing_backend: Backend for rendering operations.

    Returns:
        FrameBuffer with the composited frame data.
    """
    # 1. Build the z-sorted layer stack
    z_manager = ZOrderManager()
    sorted_layers = _sort_layers_by_z(layers, z_manager)

    # 2. Build compositing plan
    plan = _build_compositing_plan(
        layers=sorted_layers,
        frame_index=frame_index,
        resolution=resolution,
        timeline_actions=timeline_actions,
    )

    # 3. Execute composition (blend layers bottom-to-top)
    frame_buffer = _execute_composition(
        plan=plan,
        resolution=resolution,
    )

    return frame_buffer


def _sort_layers_by_z(
    layers: List[LayerEntity],
    z_manager: ZOrderManager,
) -> List[LayerEntity]:
    """
    Sort layers by z-order for proper compositing (bottom to top).
    """
    # Extract z-index and sort
    sortable = []
    for layer in layers:
        z_value = 0
        z_index = getattr(layer, "z_index", None)
        if z_index is not None:
            z_value = getattr(z_index, "value", 0)
        sortable.append((z_value, layer))

    sortable.sort(key=lambda x: x[0])
    return [layer for _, layer in sortable]


def _build_compositing_plan(
    layers: List[LayerEntity],
    frame_index: int,
    resolution: Resolution,
    timeline_actions: Optional[List[TimelineAction]] = None,
) -> CompositingPlan:
    """
    Build a compositing plan describing how to blend all layers.
    """
    compositing_layers = []

    # Build action lookup
    action_map: Dict[str, TimelineAction] = {}
    if timeline_actions:
        for action in timeline_actions:
            layer_id = getattr(action, "layer_id", None)
            if layer_id:
                action_map[str(layer_id)] = action

    for layer in layers:
        layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))

        # Determine blend mode
        blend = _get_layer_blend(layer)

        # Determine opacity (may be animated)
        opacity = _get_layer_opacity(layer, action_map.get(layer_id), frame_index)

        # Build compositing layer
        comp_layer = CompositingLayer(
            layer_id=layer_id,
            blend_mode=blend,
            opacity=opacity,
            visible=layer.visible,
        )
        compositing_layers.append(comp_layer)

    return CompositingPlan(
        layers=compositing_layers,
        resolution=resolution,
        frame_index=frame_index,
    )


def _get_layer_blend(layer: LayerEntity) -> BlendMode:
    """
    Extract blend mode from a layer entity.
    """
    blend = getattr(layer, "blend_mode", None)
    if isinstance(blend, BlendMode):
        return blend
    if isinstance(blend, str):
        try:
            return BlendMode(blend)
        except (ValueError, KeyError):
            pass
    return BlendMode.NORMAL


def _get_layer_opacity(
    layer: LayerEntity,
    action: Optional[TimelineAction],
    frame_index: int,
) -> float:
    """
    Get the effective opacity for a layer at a given frame.

    If there's an active animation action, interpolate opacity.
    Otherwise, use the layer's static opacity.
    """
    base_opacity = 1.0
    transform = getattr(layer, "transform", None)
    if transform:
        base_opacity = getattr(transform, "opacity", 1.0)

    if action is None:
        return base_opacity

    # If animated, calculate interpolated opacity
    start_time = getattr(action, "start_time", 0.0)
    duration = getattr(action, "duration", 1.0)

    if duration <= 0:
        return base_opacity

    # Simple linear fade-in for reveal actions
    target_opacity = getattr(action, "target_opacity", base_opacity)
    progress = min(max(frame_index / 24.0 - start_time, 0.0) / duration, 1.0)

    return base_opacity + (target_opacity - base_opacity) * progress


def _execute_composition(
    plan: CompositingPlan,
    resolution: Resolution,
) -> FrameBuffer:
    """
    Execute the compositing plan and produce a FrameBuffer.

    In a real implementation, this would use GPU rendering.
    Here we build the FrameBuffer with metadata about the composition.
    """
    visible_layers = [cl for cl in plan.layers if cl.visible]

    # In production, this would be actual pixel compositing.
    # Here we create a metadata-rich FrameBuffer.
    frame_buffer = FrameBuffer(
        width=getattr(resolution, "width", 1920),
        height=getattr(resolution, "height", 1080),
        frame_index=plan.frame_index,
        layer_count=len(visible_layers),
    )

    return frame_buffer


def build_compositing_manifest(
    layers: List[LayerEntity],
    resolution: Resolution,
    fps: int = 24,
    total_frames: int = 0,
) -> CompositorManifest:
    """
    Build a compositing manifest describing all layers and their render configs.

    Args:
        layers: All layers to include in the manifest.
        resolution: Target output resolution.
        fps: Target frame rate.
        total_frames: Total frame count.

    Returns:
        CompositorManifest with layer manifests and render configs.
    """
    layer_manifests = []

    for layer in layers:
        layer_id = str(layer.id) if hasattr(layer, "id") else str(id(layer))
        layer_name = getattr(layer, "name", layer_id)

        # Classify layer for rendering
        classification = _classify_for_compositing(layer)

        # Determine render config
        render_config = LayerRenderConfig(
            blend_mode=_get_layer_blend(layer),
            needs_mask=classification.get("needs_mask", False),
        )

        manifest = LayerManifest(
            id=layer_id,
            name=layer_name,
            sequence_folder=f"{layer_id}/",
            animation_type=classification.get("animation_type", "drag"),
            visible_range=(0, max(total_frames - 1, 0)),
        )

        layer_manifests.append(manifest)

    return CompositorManifest(
        total_frames=total_frames,
        fps=fps,
        duration_seconds=total_frames / max(fps, 1),
        layers=layer_manifests,
    )


def _classify_for_compositing(layer: LayerEntity) -> Dict[str, Any]:
    """
    Classify a layer for compositing purposes.
    """
    result = {
        "needs_mask": False,
        "animation_type": "drag",
    }

    # Check for masks
    masks = getattr(layer, "masks", [])
    if masks:
        result["needs_mask"] = True

    # Check blend mode
    blend = _get_layer_blend(layer)
    blend_category = _get_blend_category(blend)
    if blend_category in ("overlay", "light"):
        result["animation_type"] = "brush"

    return result


# ── Alternative composition path: RenderState-based ──────────────────

def compose_from_render_states(  # noqa: PLR0913
    states: list[RenderState],
    find_layer_func: Callable[[str], LayerEntity | None],
    layer_service: LayerRetrievalService,
    width: int,
    height: int,
    image_processor: ImageProcessingPort,
    document: Any | None = None,
    apply_reveal_mask_fn: RevealMaskFn | None = None,
    get_brush_cursor_pos_fn: BrushCursorPosFn | None = None,
    draw_brush_cursor_ui_fn: DrawCursorUIFn | None = None,
) -> Any:
    """Type-safe compositing using RenderState value objects."""
    if document:
        psd = document.create_image()
    else:
        psd = image_processor.create_empty_image(width, height, (255, 255, 255, 255))

    visible_states = [s for s in states if s.visible and s.opacity > 0]  # type: ignore[operator]
    visible_states.sort(key=lambda s: s.z_index)

    brush_cursors = []

    for state in visible_states:
        layer = find_layer_func(state.layer_id)
        if not layer:
            continue
        img = layer_service.get_layer_image(layer)
        if not img:
            continue

        raw_x = state.position.x - layer.bounds.width / 2
        raw_y = state.position.y - layer.bounds.height / 2
        pos_x, pos_y = int(raw_x), int(raw_y)

        if state.opacity < 1.0:
            img = image_processor.apply_opacity(img, state.opacity)

        if hasattr(state, "reveal_progress") and state.reveal_progress < 1.0:
            if apply_reveal_mask_fn:
                img = apply_reveal_mask_fn(img, state.reveal_progress)
                if state.reveal_progress > 0.0 and get_brush_cursor_pos_fn:
                    local_x, local_y, radius = get_brush_cursor_pos_fn(
                        layer.bounds.width, layer.bounds.height, state.reveal_progress,
                    )
                    brush_cursors.append((pos_x + local_x, pos_y + local_y, radius))

        if hasattr(state, "velocity"):
            img, blur_offset = image_processor.apply_motion_blur(img, state.velocity)
            pos_x += blur_offset[0]
            pos_y += blur_offset[1]

        shift_x = raw_x - int(raw_x)
        shift_y = raw_y - int(raw_y)
        img, sp_offset = image_processor.apply_subpixel_shift(img, shift_x, shift_y)
        pos_x += sp_offset[0]
        pos_y += sp_offset[1]

        psd = safe_paste(psd, img, (pos_x, pos_y), image_processor=image_processor)

    if draw_brush_cursor_ui_fn:
        for cursor_x, cursor_y, radius in brush_cursors:
            draw_brush_cursor_ui_fn(psd, cursor_x, cursor_y, radius)

    return psd

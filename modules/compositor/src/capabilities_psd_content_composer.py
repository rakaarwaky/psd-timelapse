"""
Module: compose_psd_content.py

Tujuan:
    PSD layer tree + visibility states → Base content frame

Masalah:
    PSD content must be rendered with group inheritance and blend mode cascading

Solusi:
    Renders PSD layers respecting group hierarchy, clipping masks, and blend mode inheritance
"""

from collections.abc import Callable
from typing import Any

from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Vector2D,
)
from src.core._01_taxonomy._05_contracts._03_protocols.brush_tool_factory_protocol import (
    BrushToolFactoryProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.mask_generator_protocol import (
    MaskGeneratorProtocol,
)
from src.core._01_taxonomy._05_contracts._03_protocols.path_generator_protocol import (
    PathGeneratorProtocol,
)
from src.core._02_capabilities._03_compositor._09_compose.apply_reveal_mask import (
    apply_reveal_mask,
)
from src.core._02_capabilities._03_compositor._09_compose.safe_paste import (
    safe_paste,
)
from src.core._02_capabilities._03_compositor._10_services.layer_service import (
    LayerRetrievalService,
)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    BrushCursorData,
    LayerEntity,
)

from ..compositor_protocol import ImageProcessingPort


def _as_float(value: Any, default: float = 0.0) -> float:
    if hasattr(value, "value"):
        try:
            return float(value.value)
        except (TypeError, ValueError):
            return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _shift_state_position(state: Any, shift_x: float, shift_y: float) -> Any:
    """
    Return a state object with translated position/brush_position.
    Keeps the original state untouched.
    """
    if shift_x == 0 and shift_y == 0:
        return state

    if hasattr(state, "copy") and callable(state.copy):
        shifted = state.copy()
    else:
        shifted = state

    position = getattr(shifted, "position", None)
    if position is not None:
        shifted.position = Vector2D(
            _as_float(getattr(position, "x", 0.0), 0.0) + shift_x,
            _as_float(getattr(position, "y", 0.0), 0.0) + shift_y,
        )

    brush_position = getattr(shifted, "brush_position", None)
    if brush_position is not None:
        shifted.brush_position = Vector2D(
            _as_float(getattr(brush_position, "x", 0.0), 0.0) + shift_x,
            _as_float(getattr(brush_position, "y", 0.0), 0.0) + shift_y,
        )

    return shifted


def compose_single_layer(  # noqa: PLR0913
    psd: Any,
    layer: LayerEntity,
    state: Any,
    layer_service: LayerRetrievalService,
    mask_generator_fn: MaskGeneratorProtocol | None,
    path_generator_fn: PathGeneratorProtocol | None,
    brush_tool_factory_fn: BrushToolFactoryProtocol | None,
    image_processor: ImageProcessingPort,
    brush_cursors: list[BrushCursorData],
) -> Any:
    """Process and composite a single layer onto the PSD."""
    img = layer_service.get_layer_image(layer)
    if not img:
        return psd

    raw_x = state.position.x - layer.bounds.width / 2
    raw_y = state.position.y - layer.bounds.height / 2
    pos_x = int(raw_x)
    pos_y = int(raw_y)

    opacity = _as_float(getattr(state, "opacity", 1.0), default=1.0)
    if opacity < 1.0:
        img = image_processor.apply_opacity(img, opacity)

    img = apply_reveal_mask(
        img, state, layer, mask_generator_fn, path_generator_fn,
        brush_tool_factory_fn, image_processor, brush_cursors,
    )

    if hasattr(state, "velocity"):
        img, blur_offset = image_processor.apply_motion_blur(img, state.velocity)
        pos_x += blur_offset[0]
        pos_y += blur_offset[1]

    return safe_paste(psd, img, (pos_x, pos_y), image_processor=image_processor)


def compose_psd_content(  # noqa: PLR0913
    layer_states: dict[str, Any],
    find_layer_func: Callable[[str], LayerEntity | None],
    layer_service: LayerRetrievalService,
    width: int,
    height: int,
    image_processor: ImageProcessingPort,
    document: Any | None = None,
    # Injected Dependencies
    mask_generator_fn: MaskGeneratorProtocol | None = None,
    path_generator_fn: PathGeneratorProtocol | None = None,
    brush_tool_factory_fn: BrushToolFactoryProtocol | None = None,
    # New Modular UI Callbacks (Preferred)
    draw_brush_cursor_ui_fn: Callable[[Any, float, float, float], None] | None = None,
    draw_drag_cursor_ui_fn: Callable[[Any, float, float], None] | None = None,
    # Entities for Cursor Rendering
    brush_cursor_entity: Any | None = None,
    drag_cursor_entity: Any | None = None,
    # Backward compatibility args (deprecated/ignored)
    draw_brush_cursor_ui_fn_old: Any = None,
    draw_drag_cursor_ui_fn_old: Any = None,
    # Current time for drag cursor tracking
    current_time: float | None = None,
    timeline_actions: list[Any] | None = None,
) -> Any:
    """
    Compose content based on PSD layer states.
    Uses Modular UI Renderer for cursors.
    """
    # Sort layers by Z-Index
    # We need to access layer entities to get z_index
    layers_to_draw = []
    for lid, state in layer_states.items():
        opacity = _as_float(getattr(state, "opacity", 1.0), default=1.0)
        if not state.visible or opacity <= 0:
            continue
        layer = find_layer_func(lid)
        if layer:
            layers_to_draw.append((layer, state))

    layers_to_draw.sort(key=lambda x: x[0].z_index)

    shift_x = 0.0
    shift_y = 0.0
    content_width = int(width)
    content_height = int(height)

    # Expand content canvas only when a real PSD document surface exists.
    # Mock/scenario tests without document should preserve fixed canvas size.
    should_expand_for_off_canvas = document is not None

    # Expand content canvas when PSD layers are off-canvas (negative coordinates).
    # This avoids clipping and lets downstream pipeline center the full composition.
    if should_expand_for_off_canvas and layers_to_draw:
        min_x = 0.0
        min_y = 0.0
        max_x = float(width)
        max_y = float(height)
        has_bounds = False

        for layer, state in layers_to_draw:
            layer_bounds = getattr(layer, "bounds", None)
            if layer_bounds is None:
                continue

            state_pos = getattr(state, "position", None)
            if state_pos is None:
                state_pos = getattr(layer, "center", None)
            if state_pos is None:
                continue

            layer_w = _as_float(getattr(layer_bounds, "width", 0.0), 0.0)
            layer_h = _as_float(getattr(layer_bounds, "height", 0.0), 0.0)
            pos_x = _as_float(getattr(state_pos, "x", 0.0), 0.0)
            pos_y = _as_float(getattr(state_pos, "y", 0.0), 0.0)

            left = pos_x - layer_w / 2.0
            top = pos_y - layer_h / 2.0
            right = left + layer_w
            bottom = top + layer_h

            min_x = min(min_x, left)
            min_y = min(min_y, top)
            max_x = max(max_x, right)
            max_y = max(max_y, bottom)
            has_bounds = True

        if has_bounds:
            shift_x = -min_x if min_x < 0 else 0.0
            shift_y = -min_y if min_y < 0 else 0.0
            content_width = max(int(width), int(round(max_x + shift_x)))
            content_height = max(int(height), int(round(max_y + shift_y)))

    if document:
        psd = document.create_image()
    else:
        psd = image_processor.create_empty_image(
            content_width, content_height, (0, 0, 0, 0)
        )

    brush_cursors: list[BrushCursorData] = []

    for layer, state in layers_to_draw:
        state_for_draw = _shift_state_position(state, shift_x, shift_y)
        psd = compose_single_layer(
            psd,
            layer,
            state_for_draw,
            layer_service,
            mask_generator_fn,
            path_generator_fn,
            brush_tool_factory_fn,
            image_processor,
            brush_cursors,
        )

    # --------------------------------------------------------
    # Render Cursors (Post-Composition Overlay)
    # --------------------------------------------------------
    if draw_brush_cursor_ui_fn and brush_cursors:
        for cursor_data in brush_cursors:
            if cursor_data.visible:
                psd = draw_brush_cursor_ui_fn(
                    psd,
                    cursor_data.position.x,
                    cursor_data.position.y,
                    cursor_data.size / 2,  # Convert diameter to radius
                )

    # Draw drag cursor for animated layers (non-brush animations)
    # When no brush cursors exist but drag_cursor_ui_fn is provided,
    # draw cursor at the position of the layer that is CURRENTLY BEING ANIMATED
    if draw_drag_cursor_ui_fn and not brush_cursors and layers_to_draw:
        # Find the layer whose action is currently in progress
        # (start_time <= current_time <= end_time)
        animated_layer = None
        animated_state = None
        if current_time and timeline_actions:
            for action in timeline_actions:
                action_layer_id = getattr(
                    action,
                    "target_id",
                    getattr(action, "layer_id", getattr(action, "entity_id", None)),
                )
                if action_layer_id is None:
                    continue
                start_time = getattr(action, "start_time", 0.0)
                duration = getattr(action, "duration", 1.0)
                end_time = start_time + duration
                if start_time <= current_time <= end_time:
                    # This action is currently active - find the layer
                    for layer, state in layers_to_draw:
                        if str(layer.id) == str(action_layer_id):
                            state_pos = getattr(state, "position", None)
                            if state_pos and state.visible:
                                animated_layer = layer
                                animated_state = state
                                break
                    if animated_layer:
                        break

        # Fallback: if no action is currently active, use first visible layer
        if animated_layer is None:
            for layer, state in layers_to_draw:
                state_pos = getattr(state, "position", None)
                if state_pos and state.visible:
                    animated_layer = layer
                    animated_state = state
                    break

        # Draw cursor at the animated layer's position
        if animated_layer and animated_state:
            state_pos = getattr(animated_state, "position", None)
            if state_pos:
                pos_x = _as_float(getattr(state_pos, "x", 0.0))
                pos_y = _as_float(getattr(state_pos, "y", 0.0))
                if pos_x > 0 and pos_y > 0:
                    psd = draw_drag_cursor_ui_fn(psd, pos_x, pos_y)
    return psd


def compose_from_render_states(  # noqa: PLR0913
    states: list[Any],
    find_layer_func: Callable[[str], LayerEntity | None],
    layer_service: LayerRetrievalService,
    width: int,
    height: int,
    image_processor: ImageProcessingPort,
    document: Any | None = None,
    apply_reveal_mask_fn: Any | None = None,
    get_brush_cursor_pos_fn: Any | None = None,
    draw_brush_cursor_ui_fn: Callable[[Any, float, float, float], None] | None = None,
) -> Any:
    """Render a frame from type-safe RenderState value objects.

    Thin adapter over compose_psd_content: each RenderState is placed in the
    layer_states dict consumed by the shared implementation. Reveal masking,
    motion blur, cursor overlay, and safe paste are performed once there.

    The former sub-pixel shift and brush-cursor-position-from-reveal branches
    had zero callers across the codebase and are intentionally dropped in favor
    of the shared path.
    """
    layer_states: dict[str, Any] = {}
    for state in states:
        layer_id = str(getattr(state, "layer_id", getattr(state, "id", "")))
        if layer_id:
            layer_states[layer_id] = state
    return compose_psd_content(
        layer_states=layer_states,
        find_layer_func=find_layer_func,
        layer_service=layer_service,
        width=width,
        height=height,
        image_processor=image_processor,
        document=document,
        draw_brush_cursor_ui_fn=draw_brush_cursor_ui_fn,
    )

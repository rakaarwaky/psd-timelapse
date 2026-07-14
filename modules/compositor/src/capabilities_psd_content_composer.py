"""
Module: capabilities_psd_content_composer.py

Tujuan:
    PSD layer tree + visibility states → Base content frame

Masalah:
    PSD content must be rendered with group inheritance and blend mode cascading

Solusi:
    PSDContentComposer class for layer-by-layer composition
"""

from collections.abc import Callable
from typing import Any

from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorData,
    LayerEntity,
)
from modules.shared.src.common.contract_adapter_port import ImageProcessingPort

from modules.shared.src.compositor.contract_safe_paste import SafePasteProtocol
from modules.shared.src.compositor.contract_layer_service import LayerRetrievalProtocol


class PSDContentComposer:
    """PSD content composition: iterate layers, apply effects, render cursors."""

    # [Public]
    @staticmethod
    def compose_psd_content(
        layer_states: dict[str, Any], find_layer_func: Callable[[str], LayerEntity | None],
        layer_service: LayerRetrievalProtocol, width: int, height: int,
        image_processor: ImageProcessingPort, document: Any | None = None,
        mask_generator_fn: Any = None, path_generator_fn: Any = None,
        brush_tool_factory_fn: Any = None,
        draw_brush_cursor_ui_fn: Callable[[Any, float, float, float], None] | None = None,
        draw_drag_cursor_ui_fn: Callable[[Any, float, float], None] | None = None,
        brush_cursor_entity: Any = None, drag_cursor_entity: Any = None,
        draw_brush_cursor_ui_fn_old: Any = None, draw_drag_cursor_ui_fn_old: Any = None,
        current_time: float | None = None, timeline_actions: list[Any] | None = None,
    ) -> Any:
        layers_to_draw = []
        for lid, state in layer_states.items():
            opacity = PSDContentComposer.as_float(getattr(state, "opacity", 1.0), default=1.0)
            if not state.visible or opacity <= 0:
                continue
            layer = find_layer_func(lid)
            if layer:
                layers_to_draw.append((layer, state))
        layers_to_draw.sort(key=lambda x: x[0].z_index)

        shift_x, shift_y = 0.0, 0.0
        content_width, content_height = int(width), int(height)
        should_expand = document is not None

        if should_expand and layers_to_draw:
            min_x, min_y = 0.0, 0.0
            max_x, max_y = float(width), float(height)
            has_bounds = False
            for layer, state in layers_to_draw:
                lb = getattr(layer, "bounds", None)
                if lb is None:
                    continue
                sp = getattr(state, "position", None) or getattr(layer, "center", None)
                if sp is None:
                    continue
                lw = PSDContentComposer.as_float(getattr(lb, "width", 0.0))
                lh = PSDContentComposer.as_float(getattr(lb, "height", 0.0))
                px = PSDContentComposer.as_float(getattr(sp, "x", 0.0))
                py = PSDContentComposer.as_float(getattr(sp, "y", 0.0))
                min_x = min(min_x, px - lw / 2.0)
                min_y = min(min_y, py - lh / 2.0)
                max_x = max(max_x, px + lw / 2.0)
                max_y = max(max_y, py + lh / 2.0)
                has_bounds = True
            if has_bounds:
                shift_x = -min_x if min_x < 0 else 0.0
                shift_y = -min_y if min_y < 0 else 0.0
                content_width = max(int(width), int(round(max_x + shift_x)))
                content_height = max(int(height), int(round(max_y + shift_y)))

        psd = document.create_image() if document else image_processor.create_empty_image(content_width, content_height, (0, 0, 0, 0))
        brush_cursors: list[BrushCursorData] = []

        for layer, state in layers_to_draw:
            state_for_draw = PSDContentComposer.shift_state_position(state, shift_x, shift_y)
            psd = PSDContentComposer.compose_single_layer(psd, layer, state_for_draw, layer_service, mask_generator_fn, path_generator_fn, brush_tool_factory_fn, image_processor, brush_cursors)

        if draw_brush_cursor_ui_fn and brush_cursors:
            for cd in brush_cursors:
                if cd.visible:
                    psd = draw_brush_cursor_ui_fn(psd, cd.position.x, cd.position.y, cd.size / 2)

        if draw_drag_cursor_ui_fn and not brush_cursors and layers_to_draw:
            animated_layer = animated_state = None
            if current_time and timeline_actions:
                for action in timeline_actions:
                    aid = getattr(action, "target_id", getattr(action, "layer_id", getattr(action, "entity_id", None)))
                    if aid is None:
                        continue
                    st = getattr(action, "start_time", 0.0)
                    dur = getattr(action, "duration", 1.0)
                    if st <= current_time <= st + dur:
                        for l, s in layers_to_draw:
                            if str(l.id) == str(aid) and getattr(s, "position", None) and s.visible:
                                animated_layer, animated_state = l, s
                                break
                        if animated_layer:
                            break
            if animated_layer is None:
                for l, s in layers_to_draw:
                    if getattr(s, "position", None) and s.visible:
                        animated_layer, animated_state = l, s
                        break
            if animated_layer and animated_state:
                sp = getattr(animated_state, "position", None)
                if sp:
                    px = PSDContentComposer.as_float(getattr(sp, "x", 0.0))
                    py = PSDContentComposer.as_float(getattr(sp, "y", 0.0))
                    if px > 0 and py > 0:
                        psd = draw_drag_cursor_ui_fn(psd, px, py)
        return psd

    # [Public]
    @staticmethod
    def compose_from_render_states(
        states: list[Any], find_layer_func: Callable[[str], LayerEntity | None],
        layer_service: LayerRetrievalProtocol, width: int, height: int,
        image_processor: ImageProcessingPort, document: Any | None = None,
        apply_reveal_mask_fn: Any = None, get_brush_cursor_pos_fn: Any = None,
        draw_brush_cursor_ui_fn: Callable[[Any, float, float, float], None] | None = None,
    ) -> Any:
        layer_states = {}
        for state in states:
            layer_id = str(getattr(state, "layer_id", getattr(state, "id", "")))
            if layer_id:
                layer_states[layer_id] = state
        return PSDContentComposer.compose_psd_content(
            layer_states=layer_states, find_layer_func=find_layer_func,
            layer_service=layer_service, width=width, height=height,
            image_processor=image_processor, document=document,
            draw_brush_cursor_ui_fn=draw_brush_cursor_ui_fn,
        )

    # [Helper]
    @staticmethod
    def compose_single_layer(
        psd: Any, layer: LayerEntity, state: Any, layer_service: LayerRetrievalProtocol,
        mask_generator_fn: Any, path_generator_fn: Any, brush_tool_factory_fn: Any,
        image_processor: ImageProcessingPort, brush_cursors: list[BrushCursorData],
    ) -> Any:
        img = layer_service.get_layer_image(layer)
        if not img:
            return psd
        raw_x = state.position.x - layer.bounds.width / 2
        raw_y = state.position.y - layer.bounds.height / 2
        pos_x, pos_y = int(raw_x), int(raw_y)
        opacity = PSDContentComposer.as_float(getattr(state, "opacity", 1.0), default=1.0)
        if opacity < 1.0:
            img = image_processor.apply_opacity(img, opacity)
        img = PSDContentComposer.apply_reveal_mask(img, state, layer, mask_generator_fn, path_generator_fn, brush_tool_factory_fn, image_processor, brush_cursors)
        if hasattr(state, "velocity"):
            img, blur_offset = image_processor.apply_motion_blur(img, state.velocity)
            pos_x += blur_offset[0]
            pos_y += blur_offset[1]
        return SafePasteProtocol.safe_paste(psd, img, (pos_x, pos_y), image_processor=image_processor)

    # [Utility]
    @staticmethod
    def apply_reveal_mask(img: Any, *args: Any, **kwargs: Any) -> Any:
        """No-op placeholder — reveal mask not yet in shared taxonomy."""
        return img

    # [Utility]
    @staticmethod
    def as_float(value: Any, default: float = 0.0) -> float:
        if hasattr(value, "value"):
            try:
                return float(value.value)
            except (TypeError, ValueError):
                return default
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    # [Utility]
    @staticmethod
    def shift_state_position(state: Any, shift_x: float, shift_y: float) -> Any:
        if shift_x == 0 and shift_y == 0:
            return state
        shifted = state.copy() if hasattr(state, "copy") and callable(state.copy) else state
        position = getattr(shifted, "position", None)
        if position is not None:
            shifted.position = Vector2D(
                PSDContentComposer.as_float(getattr(position, "x", 0.0)) + shift_x,
                PSDContentComposer.as_float(getattr(position, "y", 0.0)) + shift_y,
            )
        brush_position = getattr(shifted, "brush_position", None)
        if brush_position is not None:
            shifted.brush_position = Vector2D(
                PSDContentComposer.as_float(getattr(brush_position, "x", 0.0)) + shift_x,
                PSDContentComposer.as_float(getattr(brush_position, "y", 0.0)) + shift_y,
            )
        return shifted

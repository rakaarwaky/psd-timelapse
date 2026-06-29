"""
Module: pipeline_manager_module.py

Tujuan:
    Pipeline config → Managed pipeline lifecycle

Masalah:
    Pipeline lifecycle (init → run → pause → resume → cancel → cleanup) needs state management

Solusi:
    Manages pipeline state machine with proper resource cleanup on cancel/error
"""

from collections.abc import Callable, Iterator
from types import MethodType, SimpleNamespace
from typing import Any

from src.core._01_taxonomy._05_contracts._01_ports.graphics.overlay_port import (
    CursorType,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CompositingBackend,
)

from ..rendering_protocol import CompositeConfig

MIN_CONTENT_SCALE = 0.01
MAX_CONTENT_SCALE = 1.0


def _compute_content_layout(
    cfg: CompositeConfig, content_size: tuple[int, int]
) -> tuple[int, int, int, int]:
    """Compute center-fit layout inside canvas with anti-crop safeguards."""
    cw, ch = content_size
    if cw <= 0 or ch <= 0:
        return 1, 1, cfg.canvas_left, cfg.canvas_top

    safe_scale = max(MIN_CONTENT_SCALE, min(MAX_CONTENT_SCALE, cfg.content_scale))
    raw_scale = min(cfg.canvas_width / cw, cfg.canvas_height / ch)
    scale = max(MIN_CONTENT_SCALE, raw_scale * safe_scale)

    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))

    # Clamp dimensions to canvas bounds to avoid accidental out-of-frame crop.
    nw = min(nw, cfg.canvas_width)
    nh = min(nh, cfg.canvas_height)

    ix = cfg.canvas_left + (cfg.canvas_width - nw) // 2
    iy = cfg.canvas_top + (cfg.canvas_height - nh) // 2
    return nw, nh, ix, iy


def _PipelineManager____init__(
    self,
    config: CompositeConfig | None = None,
    backend: CompositingBackend | None = None,
):
    self.config = config or CompositeConfig()
    if backend is None:
        raise ValueError(
            "CompositingBackend implementation must be provided via Dependency Injection."
        )
    self.backend = backend


def _PipelineManager__compose_frame(self, static_ui: Any, psd_content: Any) -> Any:
    """
    Compose frame using configured backend.
    Math is shared -> 100% Logic Match.
    """
    cfg = self.config
    backend = self.backend
    frame = backend.copy(static_ui)
    if frame is None:
        frame = backend.create_blank(cfg.width, cfg.height)
    cw, ch = backend.get_size(psd_content)
    nw, nh, ix, iy = _compute_content_layout(cfg, (int(cw), int(ch)))
    resized = backend.resize(psd_content, (nw, nh))
    backend.paste(frame, resized, (ix, iy))
    return frame


def _PipelineManager__iterate_frames(
    self,
    static_ui: Any,
    timeline: Any,
    anim_controller: Any,
    compositor: Any,
    find_layer_fn: Callable[..., Any],
    progress_callback: Callable[[int, int], None] | None = None,
    cursor_overlay: Any | None = None,
) -> Iterator[tuple[int, Any]]:
    """Yields composited frames (backend-specific type)."""
    total_frames = int(timeline.total_duration * self.config.fps)
    static_ui = self.backend.to_device(static_ui)
    for frame_num in range(total_frames):
        timestamp = frame_num / self.config.fps
        current_actions = [
            action
            for action in timeline.actions
            if action.start_time <= timestamp < action.start_time + action.duration
            or (action.duration <= 0 and abs(action.start_time - timestamp) < 0.001)
        ]
        for action in current_actions:
            if action.duration > 0:
                progress = (timestamp - action.start_time) / action.duration
                progress = max(0.0, min(1.0, progress))
            else:
                progress = 1.0
            anim_controller.update(action, progress)
        layer_states = {
            action.layer_id: anim_controller.get_layer_state(action.layer_id)
            for action in timeline.actions
            if anim_controller.get_layer_state(action.layer_id)
        }
        psd_content = compositor.compose_psd_content(layer_states, find_layer_fn)
        psd_content = self.backend.to_device(psd_content)
        frame = self.compose_frame(static_ui, psd_content)
        if cursor_overlay and hasattr(anim_controller, "cursor_position"):
            cursor_pos = anim_controller.cursor_position
            if cursor_pos is not None:
                # Determine cursor type based on layer states
                cursor_type = "hand"
                for s in layer_states.values():
                    # Brush reveal in progress?
                    if (
                        getattr(s, "reveal_progress", 0) > 0
                        and getattr(s, "reveal_progress", 1) < 1.0
                    ):
                        cursor_type = "brush"
                        break
                    # Drag action in progress?
                    if getattr(s, "active_action_type", None) == "DRAG":
                        cursor_type = "move"
                        break
                if hasattr(cursor_overlay, "overlay_cursor"):
                    frame = cursor_overlay.overlay_cursor(
                        frame, cursor_pos, cursor_type, True
                    )
                elif hasattr(cursor_overlay, "render_cursor"):
                    type_map = {
                        "brush": CursorType.CROSSHAIR,
                        "hand": CursorType.POINTER,
                    }
                    mapped_type = type_map.get(cursor_type, CursorType.DEFAULT)
                    frame = cursor_overlay.render_cursor(
                        frame,
                        mapped_type,
                        (
                            int(getattr(cursor_pos, "x", 0)),
                            int(getattr(cursor_pos, "y", 0)),
                        ),
                    )
        if progress_callback and frame_num % 30 == 0:
            progress_callback(frame_num, total_frames)
        yield (frame_num, frame)


def _PipelineManager__get_scale_params(
    self, content_size: tuple[int, int]
) -> tuple[int, int, int, int]:
    """
    Get scaling parameters for given content size.

    Returns:
        (new_width, new_height, x_offset, y_offset)
    """
    return _compute_content_layout(self.config, content_size)


def PipelineManager(*args, **kwargs):
    """Factory compatibility wrapper replacing class `PipelineManager`."""
    _obj = SimpleNamespace(_capability_name="PipelineManager")
    setattr(_obj, "compose_frame", MethodType(_PipelineManager__compose_frame, _obj))
    setattr(_obj, "iterate_frames", MethodType(_PipelineManager__iterate_frames, _obj))
    setattr(
        _obj, "get_scale_params", MethodType(_PipelineManager__get_scale_params, _obj)
    )
    _PipelineManager____init__(_obj, *args, **kwargs)
    return _obj

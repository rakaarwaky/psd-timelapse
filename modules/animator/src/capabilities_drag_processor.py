"""Module: capabilities_drag_processor.py

Responsibilities:
- Implement drag animation logic (translation over paths).
- Generate drag paths.
- Track and validate drag states.
- Generate smooth human-like cursor paths.
"""

import math
from typing import List, Tuple

from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    Vector2,
)
from modules.shared.src.common.taxonomy_base_vo import (
    DragState,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    CursorType,
    BrushType,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    CursorPath,
    CursorWaypoint,
    LayerAnimState,
    LayerEntity,
)
from modules.shared.src.animator.taxonomy_animator_utils_impl import AnimatorUtils, _AnimRNG
from modules.shared.src.animator.contract_drag_path_protocol import DragPathGeneratorProtocol

# ============================================================
# SECTION: capabilities_drag_processor
# ============================================================

class DragProcessor(DragPathGeneratorProtocol):

    # [Public] Execute Drag Animation Strategy
    @staticmethod
    def animate_drag(
        state: LayerAnimState,
        target_pos: Vector2,
        eased_progress: float,
        raw_progress: float,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
    ) -> None:
        if not state.path:
            raise ValueError(
                "state.path must be set by Orchestrator before calling animate_drag"
            )
        if eased_progress == 0.0 and len(state.path.points) > 0:
            state.position = state.path.points[0]
        if state.path:
            path_len = len(state.path.points)
            if path_len > 1:
                f_idx = eased_progress * (path_len - 1)
                idx = int(f_idx)
                idx = max(0, min(idx, path_len - 1))
                next_idx = min(idx + 1, path_len - 1)
                t = f_idx - idx
                prev_pos = state.position
                p1 = state.path.points[idx]
                p2 = state.path.points[next_idx]
                new_pos = p1.lerp(p2, t)
                if prev_pos:
                    state.velocity = Vector2(new_pos.x - prev_pos.x, new_pos.y - prev_pos.y)
                state.position = new_pos
            else:
                state.position = state.path.points[0]
        state.visible = (eased_progress > 0.0)
        state.opacity = 1.0

    # [Public] Generate a drag-and-drop animation path
    @staticmethod
    def generate_drag_path(
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
        **kwargs: object,
    ) -> AnimationPath:
        if direction == "auto":
            direction = "left"
        margin = 80
        rng = AnimatorUtils.Random()
        if direction == "left":
            start_y = target_position.y + rng.uniform(-200, 200)
            start = Vector2(-margin, start_y)
        elif direction == "right":
            start = Vector2(viewport_width + margin, target_position.y)
        elif direction == "top":
            start = Vector2(target_position.x, -margin)
        else:
            start = Vector2(target_position.x, viewport_height + margin)
        if "start_position" in kwargs and kwargs["start_position"] is not None:
            start = kwargs["start_position"]
        mid_x = (start.x + target_position.x) / 2
        mid_y = (start.y + target_position.y) / 2 - 100
        control = Vector2(mid_x, mid_y)
        return AnimatorUtils.generate_quadratic_motion(
            start, control, target_position, duration=duration, segments=100
        )

    # [Utility] Normalisasi string ke DragState enum
    @staticmethod
    def resolve_drag_state(raw: str) -> DragState:
        normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
        try:
            return DragState(normalized.lower())
        except ValueError:
            try:
                return DragState[normalized]
            except KeyError:
                return next(iter(DragState))

    # [Utility] Cek apakah sedang dalam state drag aktif
    @staticmethod
    def is_dragging(state: DragState) -> bool:
        return state.value in ("dragging", "active", "moving")

    # [Utility] Cek apakah drag state idle
    @staticmethod
    def is_idle(state: DragState) -> bool:
        return state.value in ("idle", "none", "released")

    # [Public] Generate a smooth, humanlike cursor path between two points
    @staticmethod
    def generate_cursor_path(
        start: Tuple[float, float],
        end: Tuple[float, float],
        duration_frames: int,
        brush: BrushType = BrushType.ROUND,
        curve_intensity: float = 0.3,
        seed: int = 0,
    ) -> CursorPath:
        rng = _AnimRNG(seed)
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        distance = math.sqrt(dx * dx + dy * dy)
        mid_x = (start[0] + end[0]) / 2
        mid_y = (start[1] + end[1]) / 2
        if distance > 0:
            perp_x = -dy / distance
            perp_y = dx / distance
        else:
            perp_x, perp_y = 0, 0
        offset = distance * curve_intensity * (rng.random() - 0.5) * 2
        ctrl_x = mid_x + perp_x * offset
        ctrl_y = mid_y + perp_y * offset
        waypoints: List[CursorWaypoint] = []
        frames = max(duration_frames, 2)
        for i in range(frames):
            t_linear = i / (frames - 1)
            t = t_linear * t_linear * (3 - 2 * t_linear)
            inv_t = 1 - t
            x = inv_t * inv_t * start[0] + 2 * inv_t * t * ctrl_x + t * t * end[0]
            y = inv_t * inv_t * start[1] + 2 * inv_t * t * ctrl_y + t * t * end[1]
            jitter = max(0.5, distance * 0.002)
            x += rng.gauss(0, jitter)
            y += rng.gauss(0, jitter)
            if t_linear < 0.1:
                pressure = t_linear / 0.1
            elif t_linear > 0.9:
                pressure = (1 - t_linear) / 0.1
            else:
                pressure = 1.0
            waypoints.append(
                CursorWaypoint(
                    x=round(x, 1),
                    y=round(y, 1),
                    frame=i,
                    pressure=round(pressure, 3),
                )
            )
        return CursorPath(
            waypoints=waypoints,
            cursor_type=CursorType.BRUSH,
            brush_type=brush,
            total_frames=frames,
        )

    # [Public] Generate cursor paths for an entire layer sequence
    @staticmethod
    def generate_layer_cursor_paths(
        layers: List[LayerEntity],
        canvas_width: int,
        canvas_height: int,
        frames_per_move: int = 12,
    ) -> List[CursorPath]:
        paths: List[CursorPath] = []
        current_pos = (canvas_width / 2.0, canvas_height / 2.0)
        for i, layer in enumerate(layers):
            bounds = getattr(layer, "bounds", None)
            if bounds:
                target_x = getattr(bounds, "x", 0) + getattr(bounds, "width", 0) / 2
                target_y = getattr(bounds, "y", 0) + getattr(bounds, "height", 0) / 2
            else:
                target_x = canvas_width / 2.0
                target_y = canvas_height / 2.0
            target = (target_x, target_y)
            path = DragProcessor.generate_cursor_path(
                start=current_pos,
                end=target,
                duration_frames=frames_per_move,
                seed=i,
            )
            paths.append(path)
            current_pos = target
        return paths


animate_drag = DragProcessor.animate_drag
generate_drag_path = DragProcessor.generate_drag_path
resolve_drag_state = DragProcessor.resolve_drag_state
is_dragging = DragProcessor.is_dragging
is_idle = DragProcessor.is_idle
generate_cursor_path = DragProcessor.generate_cursor_path
generate_layer_cursor_paths = DragProcessor.generate_layer_cursor_paths

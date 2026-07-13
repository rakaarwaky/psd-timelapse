"""Module: capabilities_drag_processor.py

Responsibilities:
- Implement drag animation logic (translation over paths).
- Generate drag paths.
- Track and validate drag states.
- Generate smooth human-like cursor paths.
"""

from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    Vector2,
)
from modules.shared.src.common.taxonomy_base_vo import (
    DragState,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    LayerAnimState,
)
from modules.shared.src.animator.contract_drag_path_protocol import DragPathGeneratorProtocol


class _DragRNG:
    def __init__(self) -> None:
        self._s = 1

    def random(self) -> float:
        self._s = (self._s * 1103515245 + 12345) & 0x7FFFFFFF
        return self._s / 0x7FFFFFFF

    def uniform(self, a: float, b: float) -> float:
        return a + (b - a) * self.random()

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
        rng = _DragRNG()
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
        segments = 100
        points = []
        for i in range(segments + 1):
            t = i / segments
            inv_t = 1.0 - t
            x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * target_position.x
            y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * target_position.y
            points.append(Vector2(x, y))
        return AnimationPath(points=points, duration=duration, start_position=start, end_position=target_position)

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

animate_drag = DragProcessor.animate_drag
generate_drag_path = DragProcessor.generate_drag_path
resolve_drag_state = DragProcessor.resolve_drag_state
is_dragging = DragProcessor.is_dragging
is_idle = DragProcessor.is_idle

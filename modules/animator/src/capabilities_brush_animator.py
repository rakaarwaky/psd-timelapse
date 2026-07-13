"""Module: capabilities_brush_animator.py

Responsibilities:
- Implement brush drawing and reveal state animation logic.
- Drive brush cursor entities and active stroke rendering.
"""

from modules.shared.src.animator.contract_animate_brush_protocol import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    BrushCursorEntityBase,
    BrushTool,
    DragCursorEntity,
    LayerAnimState,
)
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorEntity

from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    EasingCurve,
    EasingType,
    Rect2D,
    RevealStyle,
    Vector2,
)


class _AnimRNG:
    def __init__(self, seed: object = None) -> None:
        self._s = seed if isinstance(seed, int) and seed else 1

    def random(self) -> float:
        self._s = (self._s * 1103515245 + 12345) & 0x7FFFFFFF
        return self._s / 0x7FFFFFFF

    def choice(self, seq: list):
        if not seq:
            return None
        return seq[int(self.random() * len(seq)) % len(seq)]


class BrushAnimator(AnimateBrushProtocol):
    # [Public] Wraps animate_brush instance call
    def __call__(self, state: LayerAnimState, progress: float) -> None:
        """Bridge: Wrap static method to match protocol signature."""
        self.animate_brush(state, progress)

    # [Public] Execute Brush Animation Strategy
    @staticmethod
    def animate_brush(
        state: LayerAnimState,
        progress: float,
        brush_tool: BrushTool | None = None,
        easing: EasingCurve | None = None,
    ) -> None:
        """Execute Brush Animation Strategy."""
        # Trending 2024-2025 Easings (Social Media style)
        trending_easings = [
            EasingType.EASE_OUT_EXPO,  # SPEED_RAMP
            EasingType.EASE_OUT_SINE,  # WHIP_PAN
            EasingType.EASE_IN_OUT_SINE,  # GRAVITY_FALL
            EasingType.EASE_IN_OUT_CUBIC,  # EXPLO_BURST
            EasingType.EASE_IN_QUART,  # CINEMATIC_RAMP
            EasingType.EASE_OUT_CUBIC,  # REVERSE_RAMP
        ]
        state.reveal_progress = progress
        state.opacity = 1.0
        state.velocity = Vector2(0, 0)
        # 1. Initialize Brush Size
        if brush_tool:
            state.brush_size = brush_tool.size_px
        elif state.brush_size <= 0:
            state.brush_size = BrushAnimator.calculate_brush_size(state.bounds, override_size=0.0)
        # 2. Select Easing
        if easing:
            easing_curve = easing
        else:
            seed = hash(
                (state.bounds.x, state.bounds.y, state.bounds.width, state.bounds.height)
            )
            rng = _AnimRNG(seed)
            random_type = rng.choice(trending_easings)
            easing_curve = EasingCurve(
                name=random_type.value,
                curve_type=random_type.value,
                parameters={"overshoot": 0.0},
            )
        # 3. Apply Easing to Progress
        eased_progress = easing_curve.apply(progress)
        state.reveal_progress = max(0.0, min(1.0, eased_progress))
        if progress >= 1.0:
            state.reveal_progress = 1.0
        # 4. Generate Path
        if state.path is None:
            state.path = BrushAnimator.generate_brush_path(state.bounds, brush_size=state.brush_size)
        # 5. Calculate Position
        if state.path and state.path.points:
            pts = state.path.points
            if len(pts) == 1:
                state.brush_position = pts[0]
            else:
                idx = int(eased_progress * (len(pts) - 1))
                idx = max(0, min(idx, len(pts) - 1))
                state.brush_position = pts[idx]

    # [Helper] Inlined brush-path helper (was borrowed from BrushGenerator)
    @staticmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: int = 3,
        duration: float = 1.5,
        brush_size: float = 0.0,
    ) -> AnimationPath:
        if brush_size <= 0:
            brush_size = BrushAnimator.calculate_brush_size(layer_bounds)
        radius = brush_size / 2.0
        overshoot = radius * 1.2
        start_offset = radius * 1.2
        is_vertical = layer_bounds.height > layer_bounds.width
        cx = layer_bounds.x + layer_bounds.width / 2
        cy = layer_bounds.y + layer_bounds.height / 2
        if is_vertical:
            start = Vector2(cx, layer_bounds.y - start_offset)
            end = Vector2(cx, layer_bounds.y + layer_bounds.height + overshoot)
        else:
            start = Vector2(layer_bounds.x - start_offset, cy)
            end = Vector2(layer_bounds.x + layer_bounds.width + overshoot, cy)
        segments = 600
        points = [Vector2(start.x + (end.x - start.x) * (i / segments),
                          start.y + (end.y - start.y) * (i / segments))
                  for i in range(segments + 1)]
        return AnimationPath(points=points, duration=duration, start_position=start, end_position=end)

    # [Helper] Inlined brush-size helper (was borrowed from BrushGenerator)
    @staticmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: float = 0.0) -> float:
        if override_size > 0:
            return override_size
        w = layer_bounds.width
        h = layer_bounds.height
        return min(w, h) * 1.2

    # [Public] Execute BRUSH animation update on layer state
    @staticmethod
    def update_brush_action(
        state: LayerAnimState,
        action: object,
        progress: float,
        animate_brush_fn: object,
    ) -> None:
        state.active_action_type = RevealStyle.BRUSH
        if animate_brush_fn is None:
            raise ValueError("animate_brush strategy must be injected via constructor")
        brush_tool = None
        if hasattr(action, "brush_tool") and action.brush_tool:
            brush_tool = action.brush_tool
        animate_brush_fn(state, progress, brush_tool=brush_tool, easing=action.easing)
        if hasattr(action, "path_direction"):
            direction = (
                action.path_direction.value
                if hasattr(action.path_direction, "value")
                else str(action.path_direction)
            )
            state.reveal_direction = direction
        else:
            state.reveal_direction = "horizontal"

    # [Helper] Ambil diameter brush saat ini
    @staticmethod
    def get_brush_diameter(brush: BrushCursorEntityBase) -> float:
        return brush.diameter

    # [Helper] Ambil radius efektif (setelah pressure modifier)
    @staticmethod
    def get_effective_radius(brush: BrushCursorEntityBase) -> float:
        return brush.effective_radius

    # [Helper] Ambil opacity efektif (setelah flow dan pressure)
    @staticmethod
    def get_effective_opacity(brush: BrushCursorEntityBase) -> float:
        return brush.effective_opacity

    # [Helper] Cek apakah brush sedang aktif melukis
    @staticmethod
    def is_brush_painting(brush: BrushCursorEntityBase) -> bool:
        return brush.is_active and brush.is_painting

    # [Helper] Konversi cursor entity ke summary dict
    @staticmethod
    def brush_entity_to_summary(entity: CursorEntity) -> dict:
        if isinstance(entity, BrushCursorEntity):
            return {
                "type": "brush",
                "painting": entity.is_painting,
                "active": entity.is_active,
                "position": entity.position_tuple,
            }
        elif isinstance(entity, DragCursorEntity):
            return {
                "type": "drag",
                "active": entity.is_active,
            }
        return {"type": "unknown"}

    # [Helper] Cek apakah entity adalah BrushCursorEntity
    @staticmethod
    def is_brush_type(entity: CursorEntity) -> bool:
        return isinstance(entity, BrushCursorEntity)

    # [Helper] Cek apakah entity adalah DragCursorEntity
    @staticmethod
    def is_drag_type(entity: CursorEntity) -> bool:
        return isinstance(entity, DragCursorEntity)


animate_brush = BrushAnimator.animate_brush
update_brush_action = BrushAnimator.update_brush_action
get_brush_diameter = BrushAnimator.get_brush_diameter
get_effective_radius = BrushAnimator.get_effective_radius
get_effective_opacity = BrushAnimator.get_effective_opacity
is_brush_painting = BrushAnimator.is_brush_painting
brush_entity_to_summary = BrushAnimator.brush_entity_to_summary
is_brush_type = BrushAnimator.is_brush_type
is_drag_type = BrushAnimator.is_drag_type

"""
Purpose: Implements brush drawing and reveal state animation logic for brush cursor entities.
"""

from __future__ import annotations
from typing import Any, Protocol

from modules.shared.src.animator.contract_animate_brush_protocol import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    BrushCursorEntity,
    BrushTool,
    DragCursorEntity,
    LayerAnimState,
)
from modules.shared.src.common.taxonomy_common_vo import (
    AnimationPath,
    EasingCurve,
    EasingType,
    Rect2D,
    RevealStyle,
    Vector2,
)
from modules.shared.src.animator.taxonomy_animator_constant import (
    BRUSH_OVERSHOOT_FACTOR,
    BRUSH_PATH_SEGMENTS,
    BRUSH_RADIUS_DIVISOR,
    BRUSH_START_OFFSET_FACTOR,
    OPACITY_FULL,
    PRNG_DEFAULT_SEED,
    PRNG_INCREMENT,
    PRNG_MODULUS,
    PRNG_MULTIPLIER,
)


class _AnimationActionProtocol(Protocol):
    easing: EasingCurve | None
    brush_tool: BrushTool | None
    path_direction: Any


class _AnimateBrushFnProtocol(Protocol):
    def __call__(
        self,
        state: LayerAnimState,
        progress: float,
        *,
        brush_tool: BrushTool | None = ...,
        easing: EasingCurve | None = ...,
    ) -> None: ...


AnimationAction = _AnimationActionProtocol
AnimateBrushFn = _AnimateBrushFnProtocol


class _AnimRNG:
    def __init__(self, seed: object = None) -> None:
        self._s = seed if isinstance(seed, int) and seed else PRNG_DEFAULT_SEED

    def random(self) -> float:
        self._s = (self._s * PRNG_MULTIPLIER + PRNG_INCREMENT) & PRNG_MODULUS
        return self._s / PRNG_MODULUS

    def choice(self, seq: list):
        if not seq:
            return None
        return seq[int(self.random() * len(seq)) % len(seq)]


class BrushAnimator(AnimateBrushProtocol):

    def __call__(self, state: LayerAnimState, progress: float) -> None:
        """Bridge: Wrap static method to match protocol signature."""
        self.animate_brush(state, progress)

    @staticmethod
    def animate_brush(
        state: LayerAnimState,
        progress: float,
        brush_tool: BrushTool | None = None,
        easing: EasingCurve | None = None,
    ) -> None:
        trending_easings = [
            EasingType.EASE_OUT_EXPO,
            EasingType.EASE_OUT_SINE,
            EasingType.EASE_IN_OUT_SINE,
            EasingType.EASE_IN_OUT_CUBIC,
            EasingType.EASE_IN_QUART,
            EasingType.EASE_OUT_CUBIC,
        ]
        state.reveal_progress = progress
        state.opacity = OPACITY_FULL
        state.velocity = Vector2(0, 0)
        if brush_tool:
            state.brush_size = brush_tool.size_px
        elif state.brush_size <= 0:
            state.brush_size = BrushAnimator.calculate_brush_size(state.bounds, override_size=0.0)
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
        eased_progress = easing_curve.apply(progress)
        state.reveal_progress = max(0.0, min(1.0, eased_progress))
        if progress >= 1.0:
            state.reveal_progress = 1.0
        if state.path is None:
            state.path = BrushAnimator.generate_brush_path(state.bounds, brush_size=state.brush_size)
        if state.path and state.path.points:
            pts = state.path.points
            if len(pts) == 1:
                state.brush_position = pts[0]
            else:
                idx = int(eased_progress * (len(pts) - 1))
                idx = max(0, min(idx, len(pts) - 1))
                state.brush_position = pts[idx]

    @staticmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: int = 3,
        duration: float = 1.5,
        brush_size: float = 0.0,
    ) -> AnimationPath:
        if brush_size <= 0:
            brush_size = BrushAnimator.calculate_brush_size(layer_bounds)
        radius = brush_size / BRUSH_RADIUS_DIVISOR
        overshoot = radius * BRUSH_OVERSHOOT_FACTOR
        start_offset = radius * BRUSH_START_OFFSET_FACTOR
        is_vertical = layer_bounds.height > layer_bounds.width
        cx = layer_bounds.x + layer_bounds.width / 2
        cy = layer_bounds.y + layer_bounds.height / 2
        if is_vertical:
            start = Vector2(cx, layer_bounds.y - start_offset)
            end = Vector2(cx, layer_bounds.y + layer_bounds.height + overshoot)
        else:
            start = Vector2(layer_bounds.x - start_offset, cy)
            end = Vector2(layer_bounds.x + layer_bounds.width + overshoot, cy)
        segments = BRUSH_PATH_SEGMENTS
        points = [Vector2(start.x + (end.x - start.x) * (i / segments),
                          start.y + (end.y - start.y) * (i / segments))
                  for i in range(segments + 1)]
        return AnimationPath(points=points, duration=duration, start_position=start, end_position=end)

    @staticmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: float = 0.0) -> float:
        if override_size > 0:
            return override_size
        w = layer_bounds.width
        h = layer_bounds.height
        return min(w, h) * 1.2

    @staticmethod
    def update_brush_action(
        state: LayerAnimState,
        action: "AnimationAction | None",
        progress: float,
        animate_brush_fn: "AnimateBrushFn | None",
    ) -> None:
        state.active_action_type = RevealStyle.BRUSH
        if animate_brush_fn is None:
            raise ValueError("animate_brush strategy must be injected via constructor")
        brush_tool = None
        easing = None
        path_direction = None
        if action is not None:
            if hasattr(action, "brush_tool") and action.brush_tool:
                brush_tool = action.brush_tool
            if hasattr(action, "easing"):
                easing = action.easing
            if hasattr(action, "path_direction"):
                path_direction = action.path_direction
        animate_brush_fn(state, progress, brush_tool=brush_tool, easing=easing)
        if path_direction is not None:
            direction = (
                path_direction.value
                if hasattr(path_direction, "value")
                else str(path_direction)
            )
            state.reveal_direction = direction
        else:
            state.reveal_direction = "horizontal"

    @staticmethod
    def brush_entity_to_summary(entity: object) -> dict:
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

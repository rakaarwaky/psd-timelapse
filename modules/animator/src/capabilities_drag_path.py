"""Generate deterministic, PSD-native drag keyframes."""

import math

from modules.shared.src.animator.contract_drag_path_protocol import (
    DragPathGeneratorProtocol,
)
from modules.shared.src.animator.taxonomy_animator_constant import (
    OPACITY_FULL,
    PATH_MARGIN,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    DragKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D


class DragPathAnimator(DragPathGeneratorProtocol):
    """Generate eased drag paths from a source edge to PSD-native bounds."""

    # ─── Block 1: Class Definition & Constructor ──────────────

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    @staticmethod
    def generate_drag_path(
        source_direction: SourceDirectionVO,
        target_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[DragKeyframeVO]]:
        """Generate motion and drag keyframes ending at the target bounds center."""
        target_x, target_y = DragPathAnimator._center(target_bounds)
        start_x, start_y = DragPathAnimator._source_point(
            source_direction,
            target_bounds,
            target_x,
            target_y,
        )
        duration = max(1, frame_range.end.value - frame_range.start.value)
        motion_keyframes: list[MotionKeyframeVO] = []
        drag_keyframes: list[DragKeyframeVO] = []

        for frame in range(frame_range.start.value, frame_range.end.value + 1):
            progress = (frame - frame_range.start.value) / duration
            eased = DragPathAnimator._silk_ease(progress)
            x, y = DragPathAnimator._apply_arc(
                start_x,
                start_y,
                target_x,
                target_y,
                eased,
                source_direction.value,
            )
            drag_keyframes.append(DragKeyframeVO(frame=frame, x=x, y=y))
            motion_keyframes.append(
                MotionKeyframeVO(frame=frame, x=x, y=y, opacity=OPACITY_FULL)
            )
        return motion_keyframes, drag_keyframes

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    @staticmethod
    def _center(bounds: Rect2D) -> tuple[float, float]:
        return bounds.x + bounds.width / 2.0, bounds.y + bounds.height / 2.0

    @staticmethod
    def _source_point(
        direction: SourceDirectionVO,
        bounds: Rect2D,
        target_x: float,
        target_y: float,
    ) -> tuple[float, float]:
        margin = max(PATH_MARGIN, bounds.width, bounds.height)
        value = direction.value
        if value == "left":
            return bounds.x - margin, target_y
        if value == "right":
            return bounds.x + bounds.width + margin, target_y
        if value == "top":
            return target_x, bounds.y - margin
        if value == "bottom":
            return target_x, bounds.y + bounds.height + margin
        if value == "top-left":
            return bounds.x - margin, bounds.y - margin
        if value == "top-right":
            return bounds.x + bounds.width + margin, bounds.y - margin
        if value == "bottom-left":
            return bounds.x - margin, bounds.y + bounds.height + margin
        if value == "bottom-right":
            return bounds.x + bounds.width + margin, bounds.y + bounds.height + margin
        return target_x, target_y

    @staticmethod
    def _silk_ease(progress: float) -> float:
        clamped = min(max(progress, 0.0), 1.0)
        if clamped <= 0.0:
            return 0.0
        if clamped >= 1.0:
            return 1.0
        low, high = 0.0, 1.0
        for _ in range(16):
            midpoint = (low + high) / 2.0
            x = DragPathAnimator._cubic_bezier_axis(midpoint, 0.45, 0.15)
            if x < clamped:
                low = midpoint
            else:
                high = midpoint
        return DragPathAnimator._cubic_bezier_axis((low + high) / 2.0, 0.05, 1.0)

    @staticmethod
    def _cubic_bezier_axis(t: float, p1: float, p2: float) -> float:
        inverse = 1.0 - t
        return 3.0 * inverse * inverse * t * p1 + 3.0 * inverse * t * t * p2 + t * t * t

    @staticmethod
    def _apply_arc(
        start_x: float,
        start_y: float,
        target_x: float,
        target_y: float,
        progress: float,
        source: str,
    ) -> tuple[float, float]:
        arc_strength = min(
            PATH_MARGIN / 2.0,
            math.hypot(target_x - start_x, target_y - start_y) * 0.1,
        )
        arc = math.sin(math.pi * progress) * arc_strength
        x = start_x + (target_x - start_x) * progress
        y = start_y + (target_y - start_y) * progress
        if source in {"left", "right"}:
            y += arc
        elif source in {"top", "bottom"}:
            x += arc
        return x, y


__all__ = ["DragPathAnimator"]

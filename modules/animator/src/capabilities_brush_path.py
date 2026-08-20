"""Generate deterministic, PSD-native brush reveal keyframes."""

from modules.shared.src.animator.contract_animate_brush_protocol import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.taxonomy_animator_constant import (
    BRUSH_SIZE_BASE,
    BRUSH_SIZE_PROGRESS_SCALE,
    OPACITY_FULL,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    BrushKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D


class BrushPathAnimator(AnimateBrushProtocol):
    """Generate a longest-axis brush sweep within PSD-native layer bounds."""

    # ─── Block 1: Class Definition & Constructor ──────────────

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    @staticmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[BrushKeyframeVO]]:
        """Generate a monotonic brush reveal path over the layer geometry."""
        start_x, start_y, end_x, end_y = BrushPathAnimator._sweep_endpoints(
            layer_bounds
        )
        duration = max(1, frame_range.end.value - frame_range.start.value)
        motion_keyframes: list[MotionKeyframeVO] = []
        brush_keyframes: list[BrushKeyframeVO] = []

        for frame in range(frame_range.start.value, frame_range.end.value + 1):
            progress = (frame - frame_range.start.value) / duration
            eased = BrushPathAnimator._silk_ease(progress)
            x = start_x + (end_x - start_x) * eased
            y = start_y + (end_y - start_y) * eased
            brush_keyframes.append(
                BrushKeyframeVO(
                    frame=frame,
                    pressure=float(eased),
                    size=float(BRUSH_SIZE_BASE + eased * BRUSH_SIZE_PROGRESS_SCALE),
                    opacity=OPACITY_FULL,
                )
            )
            motion_keyframes.append(
                MotionKeyframeVO(frame=frame, x=x, y=y, opacity=OPACITY_FULL)
            )
        return motion_keyframes, brush_keyframes

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    @staticmethod
    def _sweep_endpoints(bounds: Rect2D) -> tuple[float, float, float, float]:
        center_x = bounds.x + bounds.width / 2.0
        center_y = bounds.y + bounds.height / 2.0
        if bounds.width >= bounds.height:
            return bounds.x, center_y, bounds.x + bounds.width, center_y
        return center_x, bounds.y, center_x, bounds.y + bounds.height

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
            x = BrushPathAnimator._cubic_bezier_axis(midpoint, 0.45, 0.15)
            if x < clamped:
                low = midpoint
            else:
                high = midpoint
        return BrushPathAnimator._cubic_bezier_axis((low + high) / 2.0, 0.05, 1.0)

    @staticmethod
    def _cubic_bezier_axis(t: float, p1: float, p2: float) -> float:
        inverse = 1.0 - t
        return 3.0 * inverse * inverse * t * p1 + 3.0 * inverse * t * t * p2 + t * t * t


__all__ = ["BrushPathAnimator"]

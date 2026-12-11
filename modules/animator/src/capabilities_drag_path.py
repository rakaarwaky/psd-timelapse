"""Generate deterministic, PSD-native drag keyframes."""

import math

from modules.animator.src.contract_drag_path_protocol import (
    IDragPathGeneratorProtocol,
)
from modules.animator.src.taxonomy_animator_constant import (
    DRAG_ARC_DISTANCE_RATIO,
    DRAG_MIN_SANITIZED_DIMENSION,
    DRAG_OFFSCREEN_MIN_DISTANCE,
    DRAG_OFFSCREEN_SCALE_FACTOR,
    DRAG_OVERSHOOT_RATIO,
    DRAG_SETTLE_PORTION,
    MIN_REVEAL_FRAME_SPAN,
    OPACITY_FULL,
    PATH_MARGIN,
    REVEAL_FIRST_FRAME_OPACITY,
)
from modules.animator.src.taxonomy_animator_vo import (
    DragKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)
from modules.animator.src.utility_animator_silk_easing import natural_arc
from modules.shared.src.taxonomy_common_vo import Rect2D


# ─── Block 1: Module Declaration ───
class DragPathAnimator(IDragPathGeneratorProtocol):
    """Generate eased drag paths from a source edge to PSD-native bounds."""

    # ─── Block 2: Module Contract ───
    @staticmethod
    def generate_drag_path(
        source_direction: SourceDirectionVO,
        target_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[DragKeyframeVO]]:
        """Generate motion and drag keyframes ending at the target bounds center."""
        linear_fallback = not DragPathAnimator._is_valid_bounds(target_bounds)
        if linear_fallback:
            # FR-001 edge case: fall back to a valid linear path from the
            # source edge using sanitized coordinates.
            target_bounds = DragPathAnimator._sanitize_bounds(target_bounds)

        target_x, target_y = DragPathAnimator._center(target_bounds)
        start_x, start_y = DragPathAnimator._source_point(
            source_direction,
            target_bounds,
            target_x,
            target_y,
        )
        duration = max(
            MIN_REVEAL_FRAME_SPAN,
            frame_range.end.value - frame_range.start.value,
        )
        motion_keyframes: list[MotionKeyframeVO] = []
        drag_keyframes: list[DragKeyframeVO] = []

        # Lead-in frame: hold the layer at its off-screen source point one
        # frame before the drag starts so the first visible frame glides in
        # from the source edge instead of teleporting onto screen.
        # The compositor samples keyframes at frame-1, so the lead-in
        # keyframe (start - 1) is what the first visible frame (start)
        # actually reads.  Dimming it to REVEAL_FIRST_FRAME_OPACITY makes
        # the spawn read as a soft ease-in rather than a full-brightness
        # flash; the second visible frame (start + 1) samples the first
        # on-screen keyframe and returns to full opacity.
        if frame_range.start.value > 0:
            motion_keyframes.append(
                MotionKeyframeVO(
                    frame=frame_range.start.value - 1,
                    x=start_x,
                    y=start_y,
                    opacity=REVEAL_FIRST_FRAME_OPACITY,
                )
            )
            drag_keyframes.append(DragKeyframeVO(frame=frame_range.start.value - 1, x=start_x, y=start_y))

        for frame in range(frame_range.start.value, frame_range.end.value + 1):
            if frame == frame_range.end.value:
                progress = 1.0
            else:
                progress = (frame - frame_range.start.value) / duration
            eased = DragPathAnimator._settled_progress(progress)

            if linear_fallback or source_direction.value in {"top", "bottom", "center"}:
                x = start_x + (target_x - start_x) * eased
                y = start_y + (target_y - start_y) * eased
            else:
                x, y = DragPathAnimator._apply_arc(
                    start_x,
                    start_y,
                    target_x,
                    target_y,
                    eased,
                    source_direction.value,
                )
            drag_keyframes.append(DragKeyframeVO(frame=frame, x=x, y=y))
            # The compositor samples keyframes at frame-1, so the lead-in
            # keyframe (start - 1) is what the first visible frame (start)
            # actually reads. Dimming the lead-in to REVEAL_FIRST_FRAME_OPACITY
            # makes the spawn read as a soft ease-in rather than a full-brightness
            # flash. The first on-screen keyframe stays at OPACITY_FULL so every
            # frame from start onward reaches the GPU at full opacity; dimming
            # start too would extend the fade across two frames. The bg-fade on
            # the persistent background layer handles the shot-boundary crossfade.
            motion_keyframes.append(
                MotionKeyframeVO(
                    frame=frame,
                    x=x,
                    y=y,
                    opacity=OPACITY_FULL,
                )
            )
        return motion_keyframes, drag_keyframes

    # ─── Block 3: Module Helpers ───
    @staticmethod
    def _is_valid_bounds(bounds: Rect2D) -> bool:
        """Check that all bound values are finite and dimensions are positive."""
        values = (bounds.x, bounds.y, bounds.width, bounds.height)
        return (
            all(math.isfinite(value) for value in values)
            and bounds.width > 0
            and bounds.height > 0
        )

    @staticmethod
    def _sanitize_bounds(bounds: Rect2D) -> Rect2D:
        """Clamp non-finite values to origin and dimensions to a minimum."""

        def finite_or_zero(value: float) -> float:
            return value if math.isfinite(value) else 0.0

        return Rect2D(
            x=finite_or_zero(bounds.x),
            y=finite_or_zero(bounds.y),
            width=max(finite_or_zero(bounds.width), DRAG_MIN_SANITIZED_DIMENSION),
            height=max(finite_or_zero(bounds.height), DRAG_MIN_SANITIZED_DIMENSION),
        )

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
        margin = max(
            DRAG_OFFSCREEN_MIN_DISTANCE,
            bounds.width * DRAG_OFFSCREEN_SCALE_FACTOR,
            bounds.height * DRAG_OFFSCREEN_SCALE_FACTOR,
        )
        value = direction.value
        if value == "left":
            return target_x - margin, target_y
        if value == "right":
            return target_x + margin, target_y
        if value == "top":
            return target_x, target_y - margin
        if value == "bottom":
            return target_x, target_y + margin
        if value == "top-left":
            return target_x - margin, target_y - margin
        if value == "top-right":
            return target_x + margin, target_y - margin
        if value == "bottom-left":
            return target_x - margin, target_y + margin
        if value == "bottom-right":
            return target_x + margin, target_y + margin
        # "center": no entrance offset — the layer settles in place.
        return target_x, target_y

    @staticmethod
    def _settled_progress(progress: float) -> float:
        """Ease toward the target, overshoot subtly, then settle exactly at 1.0."""
        clamped = min(max(progress, 0.0), 1.0)
        settle_start = 1.0 - DRAG_SETTLE_PORTION
        if clamped < settle_start:
            # AN-13: minimum-jerk travel gives continuous velocity and
            # acceleration at lift-off and braking, the standard trajectory
            # used for natural point-to-point motion.
            travel = clamped / settle_start
            return travel**3 * (travel * (travel * 6.0 - 15.0) + 10.0)
        settle = (clamped - settle_start) / DRAG_SETTLE_PORTION
        # One positive sine lobe starts and ends at the exact destination.
        return 1.0 + math.sin(math.pi * settle) * DRAG_OVERSHOOT_RATIO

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
            math.hypot(target_x - start_x, target_y - start_y)
            * DRAG_ARC_DISTANCE_RATIO,
        )
        arc = natural_arc(progress) * arc_strength
        x = start_x + (target_x - start_x) * progress
        y = start_y + (target_y - start_y) * progress
        if source in {"left", "right"}:
            y += arc
        # top/bottom take the linear path in generate_drag_path; no arc deflection for vertical directions.
        return x, y


__all__ = ["DragPathAnimator"]

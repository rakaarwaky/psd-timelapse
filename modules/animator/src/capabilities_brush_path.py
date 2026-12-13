"""Generate deterministic, PSD-native brush reveal keyframes."""

import math

from modules.animator.src.contract_animator_protocol import (
    IAnimateBrushProtocol,
)
from modules.animator.src.taxonomy_animator_constant import (
    BRUSH_SIZE_BASE,
    BRUSH_SIZE_PROGRESS_SCALE,
    BRUSH_SIZE_PULSE_RATIO,
    BRUSH_WOBBLE_RATIO,
    MIN_REVEAL_FRAME_SPAN,
    OPACITY_FULL,
)
from modules.animator.src.taxonomy_animator_error import BrushPathError
from modules.animator.src.taxonomy_animator_vo import (
    BrushKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
)
from modules.animator.src.utility_animator_lead_in import (
    build_lead_in_brush_keyframe,
    build_lead_in_motion_keyframe,
)
from modules.animator.src.utility_animator_silk_easing import silk_ease
from modules.shared.src.taxonomy_common_vo import Rect2D


# ─── Block 1: Module Declaration ───
class BrushPathAnimator(IAnimateBrushProtocol):
    """Generate a longest-axis brush sweep within PSD-native layer bounds."""

    # ─── Block 2: Module Contract ───
    @staticmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[BrushKeyframeVO]]:
        """Generate a monotonic brush reveal path over the layer geometry."""
        BrushPathAnimator._validate_bounds(layer_bounds)
        start_x, start_y, end_x, end_y = BrushPathAnimator._sweep_endpoints(
            layer_bounds
        )
        duration = max(
            MIN_REVEAL_FRAME_SPAN, frame_range.end.value - frame_range.start.value
        )
        motion_keyframes: list[MotionKeyframeVO] = []
        brush_keyframes: list[BrushKeyframeVO] = []

        # Lead-in frame: hold the layer at rest (zero pressure) one frame
        # before the reveal starts so the first visible frame glides in from
        # the layer's native position instead of teleporting onto screen.
        # The compositor samples keyframes at frame-1, so the lead-in
        # keyframe (start - 1) is what the first visible frame (start)
        # actually reads.  It carries LEADIN_FRAME_OPACITY (currently 1.0:
        # the layer appears at full brightness on its first visible frame);
        # the second visible frame (start + 1) samples the first on-screen
        # keyframe and stays at full opacity.
        motion_keyframe = build_lead_in_motion_keyframe(frame_range, start_x, start_y)
        if motion_keyframe is not None:
            motion_keyframes.append(motion_keyframe)
        brush_keyframe = build_lead_in_brush_keyframe(
            frame_range, start_x, start_y, BRUSH_SIZE_BASE
        )
        if brush_keyframe is not None:
            brush_keyframes.append(brush_keyframe)

        for frame in range(frame_range.start.value, frame_range.end.value + 1):
            if frame == frame_range.end.value:
                progress = 1.0
            else:
                progress = (frame - frame_range.start.value) / duration
            eased = silk_ease(progress)
            x = start_x + (end_x - start_x) * eased
            y = start_y + (end_y - start_y) * eased
            # AN-17: a deterministic perpendicular stroke wobble is strongest
            # mid-stroke and exactly zero at both endpoints. Brush size breathes
            # once with the gesture while reveal pressure remains monotonic.
            envelope = math.sin(math.pi * progress)
            wobble = (
                math.sin(2.0 * math.pi * progress)
                * envelope
                * max(layer_bounds.width, layer_bounds.height)
                * BRUSH_WOBBLE_RATIO
            )
            if layer_bounds.width >= layer_bounds.height:
                y += wobble
            else:
                x += wobble
            size_pulse = 1.0 + BRUSH_SIZE_PULSE_RATIO * envelope
            brush_keyframes.append(
                BrushKeyframeVO(
                    frame=frame,
                    pressure=float(eased),
                    size=float(
                        (BRUSH_SIZE_BASE + eased * BRUSH_SIZE_PROGRESS_SCALE)
                        * size_pulse
                    ),
                    opacity=OPACITY_FULL,
                )
            )
            motion_keyframes.append(
                MotionKeyframeVO(
                    frame=frame,
                    x=x,
                    y=y,
                    opacity=OPACITY_FULL,
                )
            )
        return motion_keyframes, brush_keyframes

    # ─── Block 3: Module Helpers ───
    @staticmethod
    def _validate_bounds(bounds: Rect2D) -> None:
        """Raise when the sweep path cannot be resolved (FR-002 error case)."""
        values = (bounds.x, bounds.y, bounds.width, bounds.height)
        if not all(math.isfinite(value) for value in values):
            raise BrushPathError(
                "Unresolvable brush path: non-finite bound values "
                f"({bounds.x}, {bounds.y}, {bounds.width}, {bounds.height})."
            )
        if bounds.width <= 0 or bounds.height <= 0:
            raise BrushPathError(
                "Unresolvable brush path: zero-dimension bounds "
                f"({bounds.width}x{bounds.height}); cannot determine sweep axis."
            )

    @staticmethod
    def _sweep_endpoints(bounds: Rect2D) -> tuple[float, float, float, float]:
        center_x = bounds.x + bounds.width / 2.0
        center_y = bounds.y + bounds.height / 2.0
        if bounds.width >= bounds.height:
            return bounds.x, center_y, bounds.x + bounds.width, center_y
        return center_x, bounds.y, center_x, bounds.y + bounds.height


__all__ = ["BrushPathAnimator"]

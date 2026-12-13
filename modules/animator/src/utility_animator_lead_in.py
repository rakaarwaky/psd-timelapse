"""Shared lead-in keyframe generation for brush and drag reveal paths.

Both the brush and drag capabilities emit a lead-in keyframe one frame
before the reveal window starts, so the compositor's frame-1 sampling
reads the spawn as a glide-in rather than a teleport. This helper
centralises that logic so the two capabilities share a single source.
"""

from modules.animator.src.taxonomy_animator_constant import (
    LEADIN_FRAME_OPACITY,
)
from modules.animator.src.taxonomy_animator_vo import (
    BrushKeyframeVO,
    DragKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
)


def build_lead_in_motion_keyframe(
    frame_range: FrameRangeVO,
    x: float,
    y: float,
) -> MotionKeyframeVO | None:
    """Emit the lead-in motion keyframe, or None when the window starts at 0."""
    if frame_range.start.value <= 0:
        return None
    return MotionKeyframeVO(
        frame=frame_range.start.value - 1,
        x=x,
        y=y,
        opacity=LEADIN_FRAME_OPACITY,
    )


def build_lead_in_brush_keyframe(
    frame_range: FrameRangeVO,
    x: float,
    y: float,
    size: float,
) -> BrushKeyframeVO | None:
    """Emit the lead-in brush keyframe, or None when the window starts at 0."""
    if frame_range.start.value <= 0:
        return None
    return BrushKeyframeVO(
        frame=frame_range.start.value - 1,
        pressure=0.0,
        size=size,
        opacity=LEADIN_FRAME_OPACITY,
    )


def build_lead_in_drag_keyframe(
    frame_range: FrameRangeVO,
    x: float,
    y: float,
) -> DragKeyframeVO | None:
    """Emit the lead-in drag keyframe, or None when the window starts at 0."""
    if frame_range.start.value <= 0:
        return None
    return DragKeyframeVO(frame=frame_range.start.value - 1, x=x, y=y)


__all__ = [
    "build_lead_in_brush_keyframe",
    "build_lead_in_drag_keyframe",
    "build_lead_in_motion_keyframe",
]

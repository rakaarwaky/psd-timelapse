"""
Module: interpolate_path.py

Tujuan:
    Bézier path + frame count → Per-frame (x,y) positions

Masalah:
    Need to sample the continuous Bézier curve at discrete frame intervals

Solusi:
    Uniformly samples the Bézier curve at N frame intervals, outputs Point2D per frame
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
    Vector2D as Vector2,
)
from src.core._02_capabilities._02_animator._04_logic.interpolate_linear import (
    interpolate_linear,
)


def interpolate_path(path: AnimationPath, progress: float) -> Vector2:
    """
    Interpolate position along the path based on progress (0.0 to 1.0).
    Assumes points are linear segments distributed along the progress.

    Args:
        path: The AnimationPath containing points.
        progress: Normalized time/progress (0.0 - 1.0).

    Returns:
        Vector2 position at the given progress.
    """
    if not path.points:
        return path.start_position

    # Clamp progress
    calc_progress = max(0.0, min(1.0, progress))

    # Edge case: Single point
    if len(path.points) == 1:
        return path.points[0]

    # Map progress to segment index
    # We have N points, so N-1 segments.
    total_segments = len(path.points) - 1
    float_index = calc_progress * total_segments

    index = int(float_index)

    # Handle end of path
    if index >= total_segments:
        return path.points[-1]

    start_point = path.points[index]
    end_point = path.points[index + 1]

    # Local progress within the segment
    segment_progress = float_index - index

    return interpolate_linear(start_point, end_point, segment_progress)

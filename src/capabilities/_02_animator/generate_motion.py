"""
Module: generate_motion.py

Tujuan:
    Path + easing + frame count → Per-frame motion vectors

Masalah:
    Motion data needs both position and velocity for each frame

Solusi:
    Generates position + velocity vectors per frame by evaluating path with easing, computing finite-difference velocity
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    Vector2D as Vector2,
)


def _lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation between two values."""
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def generate_motion(
    start: Vector2,
    end: Vector2,
    duration: float,
    segments: int = 600,
) -> AnimationPath:
    """
    Generate a strictly linear interpolation path between start and end.
    High resolution (segments) is used for geometric precision.
    """
    points: list[Vector2] = []

    for i in range(segments + 1):
        t = i / segments
        x = _lerp(start.x, end.x, t)
        y = _lerp(start.y, end.y, t)
        points.append(Vector2(x, y))

    return AnimationPath(
        points=points, duration=duration, start_position=start, end_position=end
    )


def generate_quadratic_motion(
    start: Vector2,
    control: Vector2,
    end: Vector2,
    duration: float,
    segments: int = 600,
) -> AnimationPath:
    """
    Generate a quadratic Bezier path between start and end using a control point.
    """
    points: list[Vector2] = []

    for i in range(segments + 1):
        t = i / segments
        inv_t = 1.0 - t

        # B(t) = (1-t)^2 * P0 + 2(1-t)t * P1 + t^2 * P2
        x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * end.x
        y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * end.y

        points.append(Vector2(x, y))

    return AnimationPath(
        points=points, duration=duration, start_position=start, end_position=end
    )

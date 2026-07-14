# PURPOSE: Pure cubic Bézier math functions (taxonomy layer).
#
# Stateless mathematical functions used by both capabilities and infrastructure.
# No I/O — pure computation only.

from modules.shared.src.common.taxonomy_common_vo import Vector2


def cubic_bezier_point(
    p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, t: float
) -> Vector2:
    """Evaluate cubic Bézier curve at parameter ``t``."""
    u = 1 - t
    tt = t * t
    uu = u * u
    x = (uu * p0.x) + (3 * uu * t * p1.x) + (3 * u * tt * p2.x) + (tt * t * p3.x)
    y = (uu * p0.y) + (3 * uu * t * p1.y) + (3 * u * tt * p2.y) + (tt * t * p3.y)
    return Vector2(x, y)


__all__ = ["cubic_bezier_point"]

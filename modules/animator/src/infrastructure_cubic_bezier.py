"""
Module: infrastructure_cubic_bezier.py
"""
from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.animator.contract_cubic_bezier_port import CubicBezierPort

"""
Module: cubic_bezier.py

Tujuan:
    4 control points → Cubic Bézier evaluator function

Masalah:
    Standard cubic Bézier is needed by multiple modules (motion, camera, drag)

Solusi:
    Reusable cubic Bézier implementation: evaluates B(t) for any t in [0,1], supports arbitrary control points
"""


class CubicBezierEvaluator(CubicBezierPort):
    """Port implementation that evaluates a cubic Bézier via ``cubic_bezier``."""

    def cubic_bezier(
        self,
        p0: Vector2,
        p1: Vector2,
        p2: Vector2,
        p3: Vector2,
        t: float,
    ) -> Vector2:
        u = 1 - t
        tt = t * t
        uu = u * u
        x = (uu * p0.x) + (3 * uu * t * p1.x) + (3 * u * tt * p2.x) + (tt * t * p3.x)
        y = (uu * p0.y) + (3 * uu * t * p1.y) + (3 * u * tt * p2.y) + (tt * t * p3.y)
        return Vector2(x, y)


def cubic_bezier(
    p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, t: float
) -> Vector2:
    """Calculate point on cubic Bezier curve at t."""
    evaluator = CubicBezierEvaluator()
    return evaluator.cubic_bezier(p0, p1, p2, p3, t)


__all__ = [
    "CubicBezierEvaluator",
    "cubic_bezier",
]

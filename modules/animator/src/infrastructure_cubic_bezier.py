"""
Module: infrastructure_cubic_bezier.py
"""
from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.animator.contract_cubic_bezier_port import (
    CubicBezierPort as _port_cubic_bezier,
)
from modules.shared.src.animator.taxonomy_animator_bezier_math import cubic_bezier_point

"""
Module: cubic_bezier.py

Tujuan:
    4 control points -> Cubic Bezier evaluator function

Masalah:
    Standard cubic Bezier is needed by multiple modules (motion, camera, drag)

Solusi:
    Reusable cubic Bezier implementation: evaluates B(t) for any t in [0,1], supports arbitrary control points
"""


class CubicBezierEvaluator(_port_cubic_bezier):
    """Port implementation that evaluates a cubic Bezier via ``cubic_bezier``."""

    def cubic_bezier(
        self,
        p0: Vector2,
        p1: Vector2,
        p2: Vector2,
        p3: Vector2,
        t: float,
    ) -> Vector2:
        return cubic_bezier_point(p0, p1, p2, p3, t)

    @staticmethod
    def cubic_bezier_standalone(
        p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, t: float
    ) -> Vector2:
        """Calculate point on cubic Bezier curve at t."""
        return cubic_bezier_point(p0, p1, p2, p3, t)


cubic_bezier = CubicBezierEvaluator.cubic_bezier_standalone


"""
Module: generate_bezier_curve.py

Tujuan:
    Control points + sample count → Sampled (x,y) positions along curve

Masalah:
    Need discrete samples from continuous Bézier for frame-by-frame animation

Solusi:
    Samples N equidistant points along a cubic Bézier curve, outputs list of (x,y) tuples
"""

from src.core._02_capabilities._02_animator.animator_protocol import Vector2
from src.core._02_capabilities._02_animator._02_motion.cubic_bezier import cubic_bezier


def generate_bezier_curve(
    p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, segments: int = 100
) -> list[Vector2]:
    """
    Generate curve points from cubic Bezier control points.

    Args:
        p0: Start point
        p1: Control point 1
        p2: Control point 2
        p3: End point
        segments: Number of segments to divide the curve into

    Returns:
        List of Vector2 points along the curve
    """
    points: list[Vector2] = []
    for i in range(segments + 1):
        t = i / segments
        points.append(cubic_bezier(p0, p1, p2, p3, t))
    return points

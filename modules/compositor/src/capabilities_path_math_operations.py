"""
Tujuan: Menyediakan operasi geometri path di capability compositor.
Masalah: Perhitungan distance/path/bounds sebelumnya berada di taxonomy sebagai free-function.
Solusi: Memindahkan kalkulasi path ke capability module agar logic runtime berada di layer operasi.
"""

from __future__ import annotations

import math


def calculate_distance(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    """Euclidean distance between two points."""
    return math.sqrt((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2)


def calculate_path_length_approx(points: list[tuple[float, float]]) -> float:
    """Calculate approximate length by summing segment distances."""
    total = 0.0
    for idx in range(len(points) - 1):
        total += calculate_distance(points[idx], points[idx + 1])
    return total


def calculate_bounds(
    points: list[tuple[float, float]],
) -> tuple[float, float, float, float]:
    """Calculate (x, y, width, height) of point cloud."""
    if not points:
        return (0.0, 0.0, 0.0, 0.0)
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    return (x_min, y_min, x_max - x_min, y_max - y_min)


def get_centroid(points: list[tuple[float, float]]) -> tuple[float, float]:
    """Calculate average center of point cloud."""
    if not points:
        return (0.0, 0.0)
    return (
        sum(point[0] for point in points) / len(points),
        sum(point[1] for point in points) / len(points),
    )


def interpolate_points(
    p1: tuple[float, float],
    p2: tuple[float, float],
    t: float,
) -> tuple[float, float]:
    """Linear interpolation between two points at progress t (0-1)."""
    x = p1[0] + (p2[0] - p1[0]) * t
    y = p1[1] + (p2[1] - p1[1]) * t
    return (x, y)


__all__ = [
    "calculate_bounds",
    "calculate_distance",
    "calculate_path_length_approx",
    "get_centroid",
    "interpolate_points",
]

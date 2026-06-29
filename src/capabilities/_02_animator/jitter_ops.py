"""
Tujuan: Menyediakan operasi micro-jitter pada capability animator.
Masalah: Operasi jitter sebelumnya berada di taxonomy sebagai helper runtime.
Solusi: Memindahkan fungsi jitter ke capability animator agar simulasi motion berada pada layer operasi.
"""

from __future__ import annotations

import math
import random

from src.core._01_taxonomy._01_value_objects._00_primitives.motion_path import PathPoint


def apply_micro_jitter(
    point: PathPoint,
    time: float,
    amplitude: float = 0.5,
    frequency: float = 2.0,
) -> PathPoint:
    """Apply human-like micro-jitter to a path point unless it is precision locked."""
    if point.is_precision_point:
        return point

    jx = (
        math.sin(time * frequency * 2 * math.pi)
        * math.cos(time * frequency * 1.5 * math.pi)
        * amplitude
        * 0.5
    )
    jy = (
        math.cos(time * frequency * 2 * math.pi)
        * math.sin(time * frequency * 1.5 * math.pi)
        * amplitude
        * 0.5
    )

    jx += random.uniform(-amplitude * 0.1, amplitude * 0.1)
    jy += random.uniform(-amplitude * 0.1, amplitude * 0.1)

    return PathPoint(
        x=point.x + jx,
        y=point.y + jy,
        time=point.time,
        is_precision_point=point.is_precision_point,
    )


def describe_jitter() -> str:
    """Return jitter capability summary."""
    return (
        "Micro-jitter Engine: Simulates human hand variance via periodic and "
        "stochastic noise."
    )


__all__ = ["apply_micro_jitter", "describe_jitter"]

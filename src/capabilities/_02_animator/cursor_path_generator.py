"""
Module: cursor_path_generator.py

Tujuan:
    Start/end positions → Realistic cursor path with N sample points

Masalah:
    Straight-line cursor movement looks robotic and artificial

Solusi:
    Generates quadratic Bézier paths with randomized control points, smoothstep timing, micro-jitter for hand tremor, and pressure ramping
"""

from __future__ import annotations

import math
import random
from typing import List, Tuple

from ..animator_protocol import (
    BrushType,
    CursorPath,
    CursorType,
    CursorWaypoint,
    LayerEntity,
)


def generate_cursor_path(
    start: Tuple[float, float],
    end: Tuple[float, float],
    duration_frames: int,
    brush: BrushType = BrushType.ROUND,
    curve_intensity: float = 0.3,
    seed: int = 0,
) -> CursorPath:
    """
    Generate a smooth, humanlike cursor path between two points.

    The path uses a quadratic bezier curve with a randomized control
    point to simulate natural hand movement. The cursor accelerates
    at the start and decelerates at the end using ease-in-out timing.

    Args:
        start: (x, y) start position.
        end: (x, y) end position.
        duration_frames: How many frames the movement takes.
        brush: Brush type being used.
        curve_intensity: How much the path curves (0 = straight).
        seed: Random seed for reproducibility.

    Returns:
        CursorPath with interpolated waypoints.
    """
    rng = random.Random(seed)

    # Calculate distance for control point offset
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    distance = math.sqrt(dx * dx + dy * dy)

    # Randomized control point (perpendicular offset)
    mid_x = (start[0] + end[0]) / 2
    mid_y = (start[1] + end[1]) / 2

    # Perpendicular direction
    if distance > 0:
        perp_x = -dy / distance
        perp_y = dx / distance
    else:
        perp_x, perp_y = 0, 0

    offset = distance * curve_intensity * (rng.random() - 0.5) * 2
    ctrl_x = mid_x + perp_x * offset
    ctrl_y = mid_y + perp_y * offset

    # Generate waypoints along the bezier curve
    waypoints: List[CursorWaypoint] = []
    frames = max(duration_frames, 2)

    for i in range(frames):
        # Normalized time 0–1
        t_linear = i / (frames - 1)

        # Ease-in-out (smoothstep)
        t = t_linear * t_linear * (3 - 2 * t_linear)

        # Quadratic bezier: B(t) = (1-t)²P0 + 2(1-t)tP1 + t²P2
        inv_t = 1 - t
        x = inv_t * inv_t * start[0] + 2 * inv_t * t * ctrl_x + t * t * end[0]
        y = inv_t * inv_t * start[1] + 2 * inv_t * t * ctrl_y + t * t * end[1]

        # Add micro-jitter to simulate hand tremor
        jitter = max(0.5, distance * 0.002)
        x += rng.gauss(0, jitter)
        y += rng.gauss(0, jitter)

        # Pressure: ramp up at start, sustain, ramp down at end
        if t_linear < 0.1:
            pressure = t_linear / 0.1
        elif t_linear > 0.9:
            pressure = (1 - t_linear) / 0.1
        else:
            pressure = 1.0

        waypoints.append(
            CursorWaypoint(
                x=round(x, 1),
                y=round(y, 1),
                frame=i,
                pressure=round(pressure, 3),
            )
        )

    return CursorPath(
        waypoints=waypoints,
        cursor_type=CursorType.BRUSH,
        brush_type=brush,
        total_frames=frames,
    )


def generate_layer_cursor_paths(
    layers: List[LayerEntity],
    canvas_width: int,
    canvas_height: int,
    frames_per_move: int = 12,
) -> List[CursorPath]:
    """
    Generate cursor paths for an entire layer sequence.

    The cursor moves from canvas center to each layer center in order.

    Args:
        layers: Ordered list of layers (the reveal sequence).
        canvas_width: Canvas width.
        canvas_height: Canvas height.
        frames_per_move: Frames for each cursor movement.

    Returns:
        List of CursorPath objects, one per layer transition.
    """
    paths: List[CursorPath] = []
    current_pos = (canvas_width / 2.0, canvas_height / 2.0)

    for i, layer in enumerate(layers):
        bounds = getattr(layer, "bounds", None)
        if bounds:
            target_x = getattr(bounds, "x", 0) + getattr(bounds, "width", 0) / 2
            target_y = getattr(bounds, "y", 0) + getattr(bounds, "height", 0) / 2
        else:
            target_x = canvas_width / 2.0
            target_y = canvas_height / 2.0

        target = (target_x, target_y)

        path = generate_cursor_path(
            start=current_pos,
            end=target,
            duration_frames=frames_per_move,
            seed=i,
        )
        paths.append(path)
        current_pos = target

    return paths

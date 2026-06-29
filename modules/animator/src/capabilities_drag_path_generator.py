"""
Module: generate_drag_path.py

Tujuan:
    Source + target position → Smooth drag path

Masalah:
    Drag operations need natural acceleration/deceleration arcs

Solusi:
    Creates cubic Bézier drag path from source to target with ease-in-out timing
"""

import random
from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
    Vector2,
)


def generate_drag_path(
    target_position: Vector2,
    viewport_width: int,
    viewport_height: int,
    direction: str = "auto",
    duration: float = 0.8,
    **kwargs: Any,
) -> AnimationPath:
    """
    Generate a drag-and-drop animation path.

    Element flies in from off-screen to target position.

    Args:
        target_position: Final position in world space.
        viewport_width/height: Viewport dimensions.
        direction: Entry direction (left, right, top, bottom, auto).
        duration: Animation duration in seconds.

    Returns:
        AnimationPath with control points.
    """
    # 1. Determine entry point (Sidebar/Off-screen)
    # Default to "left" (common Layers Panel location)
    if direction == "auto":
        direction = "left"

    margin = 80  # Off-screen start

    # Simulate picking from a vertical stack (Sidebar)
    if direction == "left":
        # Random vertical start to simulate different layers in a list
        start_y = target_position.y + random.uniform(-200, 200)
        start = Vector2(-margin, start_y)
    elif direction == "right":
        start = Vector2(viewport_width + margin, target_position.y)
    elif direction == "top":
        start = Vector2(target_position.x, -margin)
    else:  # bottom
        start = Vector2(target_position.x, viewport_height + margin)

    # Use provided start position if explicitly passed
    if "start_position" in kwargs and kwargs["start_position"] is not None:
        start = kwargs["start_position"]

    # 2. Generate path with a slight curve (not perfectly straight)
    # We use a simple quadratic bezier for natural hand arc
    mid_x = (start.x + target_position.x) / 2
    mid_y = (start.y + target_position.y) / 2 - 100  # Moderate upward arc
    control = Vector2(mid_x, mid_y)

    from src.core._02_capabilities._02_animator._04_logic.generate_motion import (
        generate_quadratic_motion,  # noqa: PLC0415
    )

    return generate_quadratic_motion(
        start, control, target_position, duration=duration, segments=100
    )

"""
Module: calculate_start_end_positions.py

Tujuan:
    Layer bounds + direction → Start and end (x,y) for animation path

Masalah:
    Animation path endpoints must align with layer edges based on chosen direction

Solusi:
    Computes path start/end from layer bounds and direction enum (left-right, top-bottom, center-out)
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    Rect2D as Rect,
    Vector2D as Vector2,
)


def calculate_start_end_positions(
    layer_bounds: Rect, brush_size: float
) -> tuple[Vector2, Vector2]:
    """
    Calculate start and end positions for the brush path.

    Direction is fully determined by Aspect Ratio:
    - Width >= Height: Horizontal Swipe (Left -> Right)
    - Height > Width: Vertical Swipe (Top -> Bottom)

    Returns:
        (start_position, end_position)
    """
    radius = brush_size / 2.0

    # Overshoot ensures the brush completely clears the object at the end
    overshoot = radius * 1.2

    # Start Offset ensures the brush starts completely outside the object
    # 1.2 * radius gives a safe margin
    start_offset = radius * 1.2

    # Determine Direction based on Aspect Ratio
    is_vertical = layer_bounds.height > layer_bounds.width

    # Common Center coordinates
    center_x = layer_bounds.center().x
    center_y = layer_bounds.center().y

    if is_vertical:
        # Vertical Swipe (Top -> Bottom)
        # Start: Top (Outside)
        start_y = layer_bounds.y - start_offset
        start = Vector2(center_x, start_y)

        # End: Bottom (Outside)
        end_y = layer_bounds.bottom + overshoot
        end = Vector2(center_x, end_y)
    else:
        # Horizontal Swipe (Left -> Right)
        # Start: Left (Outside)
        start_x = layer_bounds.x - start_offset
        start = Vector2(start_x, center_y)

        # End: Right (Outside)
        end_x = layer_bounds.right + overshoot
        end = Vector2(end_x, center_y)

    return start, end

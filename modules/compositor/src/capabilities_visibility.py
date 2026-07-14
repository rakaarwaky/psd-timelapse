"""
Module: capabilities_visibility.py

Tujuan:
    Consolidated visibility and bounds calculation utilities.

Masalah:
    Multiple small files (visibility_checker.py, visible_world_rect.py,
    content_bounds_calculator.py) with related viewport visibility logic.

Solusi:
    Menggabungkan semua visibility-related utilities ke dalam satu file.
"""

from __future__ import annotations

from typing import Any, TYPE_CHECKING

from modules.shared.src.animator.taxonomy_animator_domain_vo import Rect

if TYPE_CHECKING:
    from src.core._01_taxonomy._01_value_objects._01_geometry.rect_value import Rect2D
    from src.core._01_taxonomy._03_aggregates._00_world import (
        WorldAggregate as WorldEntity,
    )


def get_visible_world_rect(
    camera_get_visible_rect: Any,
    output_width: int,
    output_height: int,
) -> Rect:
    """
    Get the world-space rectangle currently visible.

    Args:
        camera_get_visible_rect: Camera's get_visible_rect method.
        output_width: Viewport width in pixels.
        output_height: Viewport height in pixels.

    Returns:
        The world-space rectangle that is currently visible.
    """
    return camera_get_visible_rect(output_width, output_height)  # type: ignore[no-any-return]


def is_visible(world_rect: Rect, visible_world_rect: Rect) -> bool:
    """
    Check if a world-space rectangle is visible in the viewport.

    Args:
        world_rect: Rectangle to check visibility for.
        visible_world_rect: The currently visible world-space rectangle.

    Returns:
        True if the rectangle intersects with the visible area.
    """
    return world_rect.intersects(visible_world_rect)


def calculate_content_bounds(world: WorldEntity) -> Rect2D | None:
    """
    Calculate the union of all visible layer bounds in the world.

    Args:
        world: The WorldEntity to analyze.

    Returns:
        A Rect2D covering all visible layers, or None if no layers are visible.
    """
    layers = list(world.calculate_list_layers())
    visible_layers = [L for L in layers if L.visible]

    if not visible_layers:
        return None

    # Start with the first layer's bounds
    total_bounds = visible_layers[0].bounds

    # Union with all other layers
    for layer in visible_layers[1:]:
        total_bounds = total_bounds.union(layer.bounds)

    return total_bounds

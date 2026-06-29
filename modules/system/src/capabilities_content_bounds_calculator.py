"""
Module: calculate_content_bounds.py

Tujuan:
    WorldEntity -> Aggregate Rect2D of all visible layers

Masalah:
    Auto-fitting camera requires knowing the total bounding area of all active content, not just the canvas size.

Solusi:
    Utility that iterates through all layers in a World and computes their union bounding box.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core._01_taxonomy._01_value_objects._01_geometry.rect_value import Rect2D
    from src.core._01_taxonomy._03_aggregates._00_world import (
        WorldAggregate as WorldEntity,
    )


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

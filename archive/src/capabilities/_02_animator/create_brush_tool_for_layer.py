"""
Module: create_brush_tool_for_layer.py

Tujuan:
    Layer properties → Configured BrushTool for this specific layer

Masalah:
    Each layer needs a custom brush size, opacity, and path based on its dimensions

Solusi:
    Creates a BrushTool configured from layer area, aspect ratio, and classification
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    BrushTool,
    Rect2D as Rect,
)


def create_brush_tool_for_layer(layer_bounds: Rect, hardness: float = 0.3) -> BrushTool:
    """
    Create a properly configured BrushTool for a given layer.

    Args:
        layer_bounds: The layer's bounding rectangle.
        hardness: Edge hardness (0.0 = soft/blurry, 1.0 = sharp).

    Returns:
        A BrushTool configured for organic reveal animation.
    """
    size = max(layer_bounds.width, layer_bounds.height) * 1.1
    return BrushTool(size_px=size, hardness=hardness)

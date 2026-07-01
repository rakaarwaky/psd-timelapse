"""
Module: generate_brush_path.py

Tujuan:
    Layer bounds → Brush stroke path that reveals layer content

Masalah:
    Brush paths must follow the layer's content shape, not just straight lines

Solusi:
    Generates brush path from layer bounds with configurable BrushPathType (linear, radial, scatter)
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
    Rect2D,
)
from src.core._02_capabilities._02_animator._04_logic.calculate_brush_size import (
    calculate_brush_size,
)
from src.core._02_capabilities._02_animator._04_logic.calculate_start_end_positions import (
    calculate_start_end_positions,
)
from src.core._02_capabilities._02_animator._04_logic.generate_motion import (
    generate_motion,
)


def generate_brush_path(
    layer_bounds: Rect2D,
    complexity: int = 3,
    duration: float = 1.5,
    brush_size: float = 0.0,
) -> AnimationPath:
    """
    Generate a linear brush reveal path over a layer's bounds.
    Delegates to granular logic modules.
    Pure Geometry: No Easing applied here.
    """
    # 1. Calculate Size (if not provided)
    if brush_size <= 0:
        brush_size = calculate_brush_size(layer_bounds)

    # 2. Calculate Positions
    start, end = calculate_start_end_positions(layer_bounds, brush_size)

    # 3. Generate Motion (Pure Linear Geometry points)
    return generate_motion(start, end, duration)

"""
Module: layer_analyzer.py

Tujuan:
    PSD layer → Analyzed properties (area, complexity, position, bounds)

Masalah:
    Raw PSD layer lacks computed metrics needed for timeline planning

Solusi:
    Extracts computed metrics: area ratio, center position, coverage, bounds normalization
"""

from __future__ import annotations

from .capabilities_duration import calculate_duration
from .capabilities_layer_analysis import get_orientation
from ..scripting_protocol import LayerAnalysis, LayerEntity, Orientation


def analyze_layer(
    layer: LayerEntity, canvas_width: int, canvas_height: int
) -> LayerAnalysis:
    """
    Perform full analysis on a single layer.

    Args:
        layer: LayerEntity to analyze.
        canvas_width: Total canvas width.
        canvas_height: Total canvas height.

    Returns:
        LayerAnalysis with orientation, duration, and area ratio.
    """
    layer_area = layer.bounds.width * layer.bounds.height
    canvas_area = canvas_width * canvas_height
    area_ratio = layer_area / canvas_area if canvas_area > 0 else 0.0

    return LayerAnalysis(
        layer_id=layer.id,
        orientation=get_orientation(layer),
        duration=calculate_duration(layer, canvas_width, canvas_height),
        area_ratio=round(area_ratio, 4),
    )

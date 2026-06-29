"""
Module: get_orientation.py

Tujuan:
    Layer bounds → Orientation classification (landscape/portrait/square)

Masalah:
    Layer aspect ratio affects animation path direction and camera framing strategy

Solusi:
    Classifies layer orientation from width/height ratio for downstream path generation
"""

from __future__ import annotations

from ..scripting_protocol import LayerEntity
from ..scripting_protocol import (
    Orientation,
)


def get_orientation(layer: LayerEntity) -> Orientation:
    """
    Determine layer orientation from bounding box.

    Args:
        layer: LayerEntity to analyze.

    Returns:
        Orientation enum value.
    """
    width = layer.bounds.width
    height = layer.bounds.height

    if width > height:
        return Orientation.HORIZONTAL
    elif height > width:
        return Orientation.VERTICAL
    else:
        return Orientation.SQUARE  # Treated as HORIZONTAL for animation

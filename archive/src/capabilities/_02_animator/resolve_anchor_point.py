"""
Module: resolve_anchor_point.py

Tujuan:
    Menormalisasi titik pivot transform layer untuk animasi.

Masalah:
    Anchor masih diperlakukan ad-hoc per efek animasi tanpa kontrak
    domain yang memakai AnchorPoint taxonomy.

Solusi:
    AnchorPointMapper mengonversi AnchorPoint enum ke koordinat pixel
    absolut berdasarkan dimensi layer, dan menyediakan flip utility
    untuk mirror animation.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnchorPoint,
)


def resolve_anchor_to_pixels(
    anchor: AnchorPoint,
    layer_width: float,
    layer_height: float,
) -> tuple[float, float]:
    """
    Konversi AnchorPoint enum ke koordinat pixel absolut
    berdasarkan dimensi layer.

    Returns:
        Tuple (pixel_x, pixel_y).
    """
    nx, ny = anchor.coordinates
    return (nx * layer_width, ny * layer_height)


def flip_anchor_horizontal(anchor: AnchorPoint) -> AnchorPoint:
    """Flip anchor secara horizontal untuk mirror animation."""
    return anchor.flip_horizontal()


def flip_anchor_vertical(anchor: AnchorPoint) -> AnchorPoint:
    """Flip anchor secara vertikal untuk flip animation."""
    return anchor.flip_vertical()


__all__ = [
    "resolve_anchor_to_pixels",
    "flip_anchor_horizontal",
    "flip_anchor_vertical",
]

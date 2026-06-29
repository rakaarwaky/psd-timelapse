"""
Module: apply_subpixel_shift.py

Tujuan:
    Layer image + sub-pixel offset → Anti-aliased shifted image

Masalah:
    Pixel-snapped positions cause jittery animation; sub-pixel smoothing is needed

Solusi:
    Applies bilinear interpolation for sub-pixel positioning, producing anti-aliased output
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    ImageProcessorProtocol,
)


def apply_subpixel_shift(
    img: Any,
    shift_x: float,
    shift_y: float,
    padding: int,
    image_processor: ImageProcessorProtocol,
) -> tuple[Any, tuple[int, int]]:
    """
    Apply sub-pixel shift via image_processor.
    """
    return image_processor.apply_subpixel_shift(img, shift_x, shift_y, padding)

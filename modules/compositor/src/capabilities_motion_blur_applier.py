"""
Module: apply_motion_blur.py

Tujuan:
    Layer image + velocity vector → Motion-blurred image

Masalah:
    Fast-moving elements look unrealistic without motion blur

Solusi:
    Applies directional blur based on velocity magnitude and direction using kernel convolution
"""

from typing import Any
from ..compositor_protocol import ImageProcessingPort

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    Vector2D as Vector2,
)


def apply_motion_blur(
    img: Any, 
    velocity: Vector2,
    image_processor: ImageProcessingPort
) -> tuple[Any, tuple[int, int]]:
    """Apply motion blur via image_processor port."""
    return image_processor.apply_motion_blur(img, velocity)

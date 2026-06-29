"""
Module: apply_opacity.py

Tujuan:
    Layer image + opacity value → Opacity-adjusted image

Masalah:
    Layer opacity must be applied before compositing for correct alpha blending

Solusi:
    Modifies alpha channel by multiplying with opacity value (0.0-1.0)
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    ImageProcessorProtocol,
)


def apply_opacity(
    img: Any, opacity: float, image_processor: ImageProcessorProtocol
) -> Any:
    """
    Apply opacity to image alpha channel via image_processor.
    """
    return image_processor.apply_opacity(img, opacity)

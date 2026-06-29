"""
Module: apply_mask_to_layer.py

Tujuan:
    Layer image + alpha mask → Masked layer image

Masalah:
    Brush reveal needs to apply a progressive mask to control which pixels are visible

Solusi:
    Multiplies layer alpha channel by mask values, producing partially visible layer
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    LayerEntity,
    RevealMaskEntity,
)


def apply_mask_to_layer(
    layer_image: LayerEntity, mask: RevealMaskEntity, image_processor: Any
) -> Any:
    """
    Apply reveal mask to layer image.

    Args:
        layer_image: Original layer image (RGBA)
        mask: Reveal mask (grayscale)
        image_processor: REQUIRED ImageProcessingPort implementation.

    Returns:
        Masked layer image with updated alpha channel

    Raises:
        ValueError: If image_processor is not provided.
    """
    if image_processor is None:
        raise ValueError("image_processor (ImageProcessingPort) must be provided.")
    return image_processor.apply_mask(layer_image, mask)

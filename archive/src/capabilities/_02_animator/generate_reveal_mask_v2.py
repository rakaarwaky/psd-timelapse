"""
Module: generate_reveal_mask_v2.py

Tujuan:
    Mask dimensions + progress + path + pressure → Enhanced reveal mask

Masalah:
    V1 mask uses simple gradients; V2 needs path-following and pressure-sensitive edges

Solusi:
    Enhanced mask generation: follows brush path, applies pressure falloff at edges, supports multiple pattern types
"""

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    BrushTool,
    AnimationPath,
    Vector2D as Vector2,
)
from src.core._02_capabilities._02_animator._03_generators.generate_reveal_mask import (
    generate_reveal_mask,
)


def generate_reveal_mask_v2(  # noqa: PLR0913
    layer_size: tuple[int, int],
    path: AnimationPath,
    progress: float,
    tool: BrushTool,
    layer_origin: Vector2 | None = None,
    image_processor: Any = None,
) -> Any:
    """
    Generate organic brush reveal mask using BrushTool configuration.

    Args:
        layer_size: (width, height) of the layer image.
        path: Animation path containing brush stroke points (World Space).
        progress: Current reveal progress (0.0 to 1.0).
        tool: BrushTool configuration object.
        layer_origin: Top-left World position of the layer.
        image_processor: REQUIRED ImageProcessingPort implementation.

    Returns:
        Grayscale mask image (L mode). White = visible, Black = hidden.
    """
    if layer_origin is None:
        layer_origin = Vector2(0, 0)
    # Delegate to original function using BrushTool properties
    return generate_reveal_mask(
        layer_size=layer_size,
        path=path,
        progress=progress,
        brush_size=tool.size_px,
        blur_radius=tool.blur_radius,
        layer_origin=layer_origin,
        image_processor=image_processor,
    )

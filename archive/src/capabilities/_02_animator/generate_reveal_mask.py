"""
Module: generate_reveal_mask.py

Tujuan:
    Mask dimensions + progress + pattern → Progressive reveal mask

Masalah:
    Brush reveal needs a mask that progressively exposes layer pixels along a path

Solusi:
    Generates a grayscale mask image where white=revealed based on progress value and directional pattern
"""

from __future__ import annotations

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    Vector2D as Vector2,
)


def generate_reveal_mask(  # noqa: PLR0913
    layer_size: tuple[int, int],
    path: AnimationPath,
    progress: float,
    brush_size: float,
    blur_radius: float = 15.0,
    layer_origin: Vector2 | None = None,
    image_processor: Any = None,
) -> Any:
    """
    Generate organic brush reveal mask.

    Args:
        layer_size: (width, height) of the layer image
        path: Animation path containing brush stroke points (World Space)
        progress: Current reveal progress (0.0 to 1.0)
        brush_size: Diameter of brush stroke
        blur_radius: Edge blur for organic feel
        layer_origin: Top-left World position of the layer
        image_processor: REQUIRED ImageProcessingPort implementation.

    Returns:
        Grayscale mask image (L mode). White = visible, Black = hidden.

    Raises:
        ValueError: If image_processor is not provided.
    """
    if layer_origin is None:
        layer_origin = Vector2(0, 0)

    if image_processor is None:
        raise ValueError("image_processor (ImageProcessingPort) must be provided.")

    processor = image_processor
    width, height = layer_size

    # Create black mask (invisible start)
    mask = processor.create_canvas(width, height, (0, 0, 0, 255))

    # Support for both AnimationPath (has .points) and MotionPath (has .keyframes / .to_points)
    points = getattr(path, "points", None)
    if points is None and hasattr(path, "to_points"):
        points = path.to_points()

    if not path or not points:
        # No path = full reveal at progress 1.0
        if progress >= 1.0:
            return processor.create_canvas(width, height, (255, 255, 255, 255))
        return mask

    # Calculate brush radius
    brush_radius = brush_size / 2

    # Calculate how many points to draw based on progress
    total_points = len(points)
    current_idx = int(progress * (total_points - 1))
    current_idx = max(0, min(current_idx, total_points - 1))

    # Draw cumulative path strokes
    for i in range(current_idx + 1):
        pt = points[i]

        # Transform World Space -> Layer Local Space
        lx = pt.x - layer_origin.x
        ly = pt.y - layer_origin.y

        # Draw circle at each point
        mask = processor.draw_ellipse(
            mask,
            (int(lx - brush_radius), int(ly - brush_radius)),
            (int(lx + brush_radius), int(ly + brush_radius)),
            color=(255, 255, 255, 255),
            fill=True,
        )

    # Apply gaussian blur for smooth organic edge
    if blur_radius > 0:
        mask = processor.gaussian_blur(mask, blur_radius)

    return mask

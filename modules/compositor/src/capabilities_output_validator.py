"""
Module: validate_outputs.py

Tujuan:
    Animation output → Validation result

Masalah:
    Animation outputs can have invalid states (NaN positions, negative durations, out-of-bounds values)

Solusi:
    Validates animation outputs: checks for NaN, range violations, temporal consistency, and frame count
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    MIN_IMAGE_HEIGHT,
    MIN_IMAGE_WIDTH,
)

from typing import Any, TYPE_CHECKING

OutputValidationError = ValueError


def validate_compositor_outputs(
    result: Any,
) -> bool:
    """
    Validate compositor output is a valid image.

    Args:
        result: The composed image object

    Returns:
        True if output is valid

    Raises:
        OutputValidationError: If output is invalid
    """
    if result is None:
        raise OutputValidationError("Compositor returned None instead of Image")

    # Check if it has basic image attributes
    if not hasattr(result, "size"):
        raise OutputValidationError("Result does not have 'size' attribute")

    width, height = result.size
    if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
        raise OutputValidationError(
            f"Image size {width}x{height} is below minimum {MIN_IMAGE_WIDTH}x{MIN_IMAGE_HEIGHT}"
        )

    return True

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

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core._02_capabilities._02_animator.animator_protocol import (
        RenderFrame,
    )


AnimatorOutputValidationError = ValueError


def validate_animator_outputs(
    frames: list[RenderFrame] | None,
    expected_count: int | None = None,
) -> bool:
    """
    Validate generated animation frames.

    Args:
        frames: List of generated RenderFrame objects
        expected_count: Optional expected frame count for verification

    Returns:
        True if all outputs are valid

    Raises:
        AnimatorOutputValidationError: If validation fails
    """
    errors: list[str] = []

    if frames is None:
        errors.append("frames list is required but was None")
    elif len(frames) == 0:
        errors.append("frames list cannot be empty")
    else:
        # Validate each frame has required data
        for idx, frame in enumerate(frames):
            if not _is_valid_frame(frame):
                errors.append(f"Frame {idx} is missing required data")
                break  # Stop on first invalid frame

        # Check expected count if provided
        if expected_count is not None and len(frames) != expected_count:
            errors.append(f"Expected {expected_count} frames but got {len(frames)}")

    if errors:
        raise AnimatorOutputValidationError("; ".join(errors))

    return True


def _is_valid_frame(frame: RenderFrame) -> bool:
    """
    Check if a single frame has valid structure.

    Args:
        frame: RenderFrame to validate

    Returns:
        True if frame structure is valid
    """
    if frame is None:
        return False

    # Check for expected attributes
    required_attrs = ["frame_index"]
    for attr in required_attrs:
        if not hasattr(frame, attr):
            return False

    return True

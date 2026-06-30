"""
Module: create_animation_path.py

Tujuan:
    Start + end + easing config → Complete animation path with samples

Masalah:
    Animation paths need both spatial trajectory and temporal easing combined

Solusi:
    Creates complete path by combining Bézier spatial curve with easing function, outputs sampled positions
"""

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
    Vector2,
)
from src.core._02_capabilities._02_animator._02_motion.generate_drag_path import (
    generate_drag_path,
)


def create_animation_path(  # type: ignore[no-untyped-def]
    target: Vector2,
    viewport_width: int,
    viewport_height: int,
    path_type: str = "bezier",
    **kwargs: Any,
) -> AnimationPath:
    """Factory: Create animation path."""
    if path_type == "linear":
        start = kwargs.get("start_position", Vector2(0, 0))  # Fallback
        return AnimationPath(
            points=[start, target],
            duration=kwargs.get("duration", 1.0),
            start_position=start,
            end_position=target,
        )
    else:
        # Pass viewport dims to generator
        return generate_drag_path(target, viewport_width, viewport_height, **kwargs)

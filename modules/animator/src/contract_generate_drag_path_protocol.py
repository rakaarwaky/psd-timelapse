"""
File: generate_drag_path_protocol.py

Tujuan:
    Provides a concrete drag path generator matching GenerateDragPathProtocol.

Masalah:
    The Animator needs to synthesize linear or curved cursor movements towards targets based
    on configuration without holding bulky infrastructure classes in its domain model.

Solusi:
    Implement generate_drag_path replacing the stub.
"""

from typing import Any

from src.core._01_taxonomy._01_value_objects._00_primitives.vector_value import (
    Vector2,
)
from src.core._01_taxonomy._01_value_objects._03_spatial.animation_path_value import (
    AnimationPath,
)
from src.core._01_taxonomy._05_contracts._03_protocols.generate_drag_path_protocol import (
    GenerateDragPathProtocol,
)


def generate_drag_path(
    target_position: Vector2,
    viewport_width: int,
    viewport_height: int,
    direction: str = "auto",
    duration: float = 0.8,
    **kwargs: Any,
) -> AnimationPath:
    """
    Generates an explicit AnimationPath towards the provided target position.
    """
    # Simulate a starting point (often center or edge depending on direction heuristics)
    start_x = viewport_width / 2.0
    start_y = viewport_height

    if direction == "left":
        start_x = viewport_width
        start_y = target_position.y
    elif direction == "right":
        start_x = 0
        start_y = target_position.y

    start_pos = Vector2(start_x, start_y)
    distance = start_pos.distance_to(target_position)

    # Very straight path for simplicity
    waypoints = [start_pos, target_position]

    return AnimationPath(waypoints=waypoints, length=distance, is_closed=False)


_assert_generate_drag_path: GenerateDragPathProtocol = generate_drag_path

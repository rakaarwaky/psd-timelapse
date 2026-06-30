"""
Module: factory_timeline.py

Tujuan:
    Menyediakan factory timeline untuk skenario drag-and-drop: timeline dengan ordered layers yang dapat direorder.

Masalah:
    Timeline mock yang tidak mendukung reordering tidak dapat digunakan untuk test drag-and-drop.

Solusi:
    Factory function yang menghasilkan mutable timeline dengan API reorder yang dapat divalidasi.
"""

from tests._00_foundation.mock_layer_factory import MockGrid

from tests._00_foundation.domain_imports import Action, ActionType, TimelineEntity
from tests._00_foundation.domain_imports import Vector2


def create_timeline(layers: list[MockGrid]) -> TimelineEntity:
    """Create and populate the timeline with drag actions."""
    timeline = TimelineEntity()

    # Drag definitions: layer_index, start, duration, target_pos
    drag_defs = [
        (0, 0.0, 3.0, Vector2(500, 300)),
        (1, 3.5, 3.0, Vector2(550, 500)),
        (2, 7.0, 3.0, Vector2(100, 100)),
    ]

    for idx, start, duration, target in drag_defs:
        layer_id = layers[idx].id
        action = Action(layer_id, ActionType.DRAG, start, duration, target)
        timeline.calculate_add_action(action)

    return timeline

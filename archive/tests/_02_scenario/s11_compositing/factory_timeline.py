"""
Module: factory_timeline.py

Tujuan:
    Menyediakan factory untuk membangun TimelineEntity mock dengan render states terkonfigurasi untuk compositing.

Masalah:
    Timeline mock yang tidak konsisten antar test file bisa menyebabkan false positives atau false negatives.

Solusi:
    Factory function deterministik yang menghasilkan timeline dengan layer dan action yang sudah diketahui.
"""

from tests._00_foundation.domain_imports import (
    Action,
    ActionType,
    TimelineEntity,
    Vector2,
)


def build_compositing_timeline(layers) -> TimelineEntity:
    """Build animation timeline with DRAG and BRUSH actions.

    Args:
        layers: List of layer objects from the PSD.

    Returns:
        TimelineEntity with configured actions.
    """
    layer_hoodie, layer_arm_right, layer_arm_left, layer_logo = layers[:4]
    print(f"Hoodie: {layer_hoodie.name}, Logo: {layer_logo.name}")

    timeline = TimelineEntity()

    # DRAG Hoodie
    start_pos = layer_hoodie.position
    target_pos = Vector2(start_pos.x + 100, start_pos.y)
    timeline.calculate_add_action(
        Action(layer_hoodie.id, ActionType.DRAG, 0.5, 2.0, target_pos)
    )

    # BRUSH Reveals
    for idx, layer in enumerate([layer_arm_right, layer_arm_left, layer_logo]):
        timeline.calculate_add_action(
            Action(layer.id, ActionType.BRUSH, 3.0 + (idx * 0.5), 2.0, Vector2(0, 0))
        )

    return timeline

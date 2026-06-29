"""
Module: factory_animator.py

Tujuan:
    Menyediakan factory untuk membangun Animator instance dalam skenario drag-and-drop s16.

Masalah:
    Animator yang diinstantiasi secara berbeda di setiap test menyebabkan inkonsistensi dalam hasil animasi.

Solusi:
    Factory function yang menggunakan context_render dan mengembalikan Animator yang sudah terkonfigurasi.
"""

from tests._00_foundation.domain_imports import (
    AnimatorAgent,
    Vector2,
    create_animator,
)
from tests._00_foundation.mock_layer_factory import MockGrid


def create_initialized_animator(
    layers: list[MockGrid], width: int = 800, height: int = 600
) -> AnimatorAgent:
    """Create animator and set initial states for the layers."""
    anim_controller = create_animator(width, height)
    anim_controller.calculate_initialize_layers(layers)

    initial_positions = [
        Vector2(250, 300),
        Vector2(550, 200),
        Vector2(550, 425),
    ]

    for idx, pos in enumerate(initial_positions):
        if idx < len(layers):
            s = anim_controller.get_layer_state(layers[idx].id)
            s.position = pos
            s.reveal_progress = 1.0
            s.visible = False

    return anim_controller

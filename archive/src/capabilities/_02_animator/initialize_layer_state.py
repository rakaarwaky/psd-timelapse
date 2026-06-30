"""
Module: initialize_layer_state.py

Tujuan:
    Layer entity → Initial LayerAnimState for animation start

Masalah:
    Each layer needs a valid initial state (position, opacity, visibility) before animation begins

Solusi:
    Creates initial LayerAnimState with default position from layer bounds, opacity=0, visibility=hidden
"""

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    LayerAnimState,
    Vector2,
)


def initialize_layer_state(layer: Any) -> LayerAnimState:
    """
    Create initial animation state for a layer.

    Args:
        layer: LayerEntity object OR layer ID string

    Returns:
        Initialized LayerAnimState
    """
    if isinstance(layer, str):
        # String ID mode: initialize with default values
        return LayerAnimState(position=Vector2(0, 0), opacity=1.0, visible=True)

    # LayerEntity mode: use actual layer properties
    opacity_val = (
        layer.opacity.value if hasattr(layer.opacity, "value") else float(layer.opacity)
    )

    return LayerAnimState(
        position=layer.position,
        opacity=opacity_val,
        visible=layer.visible,
        bounds=layer.bounds,
    )

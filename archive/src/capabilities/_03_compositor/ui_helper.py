"""
Module: ui_helper.py

Tujuan:
    Frame + UI config → Frame with Photoshop UI overlay

Masalah:
    Timelapse needs a Photoshop-like UI overlay for visual authenticity

Solusi:
    Renders Photoshop interface elements (toolbar, panels, layers palette) as overlay onto the frame
"""

from typing import Any

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    WorldEntity,
)


def build_ui_layer_list(world: WorldEntity) -> list[dict[str, Any]]:
    """
    Build layer info list for UI panel display.

    Args:
        world: The loaded WorldEntity

    Returns:
        List of dicts containing layer metadata for UI
    """
    if not world:
        return []

    layers = []
    # Iterate visible layers
    # Note: scene.calculate_iterate_visible() yields LayerEntity
    for layer in world.scene.calculate_iterate_visible():
        layers.append(
            {
                "name": layer.name,
                "visible": layer.visible,
                "locked": layer.name.lower() == "background",  # Background = locked
            }
        )
    return layers

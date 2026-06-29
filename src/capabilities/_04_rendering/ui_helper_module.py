"""
Module: ui_helper_module.py

Tujuan:
    UI config → Photoshop UI overlay renderer

Masalah:
    Timelapse needs authentic Photoshop interface overlay

Solusi:
    Module that renders Photoshop UI elements as overlay: toolbar, panels, status bar
"""

from typing import Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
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

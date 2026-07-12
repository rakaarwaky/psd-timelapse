"""
Module: data_easing_config.py

Tujuan:
    Menyediakan konfigurasi easing (type, control points, duration) untuk skenario brush easing s10.

Masalah:
    Konfigurasi easing yang tersebar di test file tidak konsisten dan sulit di-refactor.

Solusi:
    Mendefinisikan konstanta easing config terpusat yang digunakan oleh semua test s10.
"""

from itertools import cycle
from typing import Any

from tests._00_foundation.domain_imports import (
    ActionType,
    EasingType,
    Vector2,
)

# Canvas dimensions
SCENE_WIDTH = 800
SCENE_HEIGHT = 600
FPS = 30

# Animation timing
ACTION_DURATION = 3.0  # seconds per easing demo
GAP_BETWEEN_ACTIONS = 0.5  # pause between actions

# Get all easing types from domain
ALL_EASINGS = list(EasingType)

# Colors for visual distinction (cycling)
COLORS = [
    (255, 100, 150, 255),  # Pink
    (100, 255, 200, 255),  # Mint
    (200, 150, 255, 255),  # Purple
    (255, 200, 100, 255),  # Orange
    (100, 200, 255, 255),  # Blue
    (200, 255, 100, 255),  # Lime
]

# Layout positions for layers (horizontal bars stacked vertically)
LAYER_POSITIONS = [
    {"x": 400, "y": 130, "w": 700, "h": 100},  # Top bar
    {"x": 400, "y": 270, "w": 700, "h": 100},  # Middle bar
    {"x": 400, "y": 410, "w": 700, "h": 100},  # Bottom bar
]


def _generate_layers_config() -> list[dict[str, Any]]:
    """Generate layer configuration for all easing types."""
    color_cycle = cycle(COLORS)
    layers = []

    for i, easing in enumerate(ALL_EASINGS):
        pos_idx = i % len(LAYER_POSITIONS)
        pos = LAYER_POSITIONS[pos_idx]

        layers.append(
            {
                "id": f"Easing_{easing.name}",
                "color": next(color_cycle),
                "size": (pos["w"], pos["h"]),
                "position": (pos["x"], pos["y"]),
                "z_index": i,
                "easing_type": easing,
                "label": easing.name,
            }
        )

    return layers


def _generate_actions_config(layers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate action configuration with staggered timing and easing curves."""
    actions = []
    current_time = 0.0

    # Group layers into scenes of 3
    items_per_scene = 3
    for scene_idx in range(0, len(layers), items_per_scene):
        scene_layers = layers[scene_idx : scene_idx + items_per_scene]

        for layer in scene_layers:
            easing_type = layer["easing_type"]

            actions.append(
                {
                    "layer_id": layer["id"],
                    "type": ActionType.BRUSH,
                    "start": current_time,
                    "duration": ACTION_DURATION,
                    "payload": Vector2(0, 0),
                    "easing_type": easing_type,
                    "easing_name": easing_type.value,
                    "y_pos": layer["position"][1],
                }
            )

        # Move to next scene (all 3 items in scene run concurrently)
        current_time += ACTION_DURATION + GAP_BETWEEN_ACTIONS

    return actions


# Pre-generated configs
LAYERS_CONFIG = _generate_layers_config()
ACTIONS_CONFIG = _generate_actions_config(LAYERS_CONFIG)

# Calculate total duration for video
TOTAL_SCENES = (len(ALL_EASINGS) + 2) // 3  # ceil division
TOTAL_DURATION = TOTAL_SCENES * (ACTION_DURATION + GAP_BETWEEN_ACTIONS)

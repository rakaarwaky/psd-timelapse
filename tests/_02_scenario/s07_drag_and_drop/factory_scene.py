"""
Module: factory_scene.py

Tujuan:
    Menyediakan factory untuk membangun scene (layer arrangement) dalam skenario drag-and-drop s16.

Masalah:
    Scene yang berbeda di setiap test mempersulit perbandingan hasil sebelum dan sesudah drag.

Solusi:
    Factory function yang menghasilkan scene dengan layer arrangement terkontrol untuk komparasi.
"""

from tests._00_foundation.domain_imports import SceneEntity, WorldEntity
from tests._00_foundation.mock_layer_factory import MockGrid


def create_layers() -> list[MockGrid]:
    """Create the specific layers for the drag test."""
    return [
        MockGrid("GreenRect", (100, 255, 100, 255), 100, 100, 300, 400, 0),
        MockGrid("YellowBox", (255, 255, 100, 255), 450, 100, 200, 200, 1),
        MockGrid("MagentaBox", (255, 100, 255, 255), 450, 350, 200, 150, 2),
    ]


def create_world(
    layers: list[MockGrid], width: int = 800, height: int = 600
) -> WorldEntity:
    """Create a WorldEntity populated with the given layers."""
    scene = SceneEntity()
    for layer in layers:
        scene.calculate_add_layer(layer)
    return WorldEntity(width, height, scene)

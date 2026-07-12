"""
Module: mock_psd_adapter.py

Tujuan:
    Menyediakan mock PSD adapter yang mengembalikan layer brush dengan easing properties untuk test s10.

Masalah:
    PSD adapter nyata bergantung pada file PSD fisik; tanpa mock, test tidak dapat berjalan secara isolated.

Solusi:
    Mock yang mengimplementasikan PsdInputPort dengan layer brush dan easing metadata yang sudah terkonfigurasi.
"""

from pathlib import Path
from typing import Any

from tests._00_foundation.domain_imports import PsdPort, SceneEntity, WorldEntity
from tests._00_foundation.mock_layer_factory import MockGrid

from .data_easing_config import LAYERS_CONFIG, SCENE_HEIGHT, SCENE_WIDTH


class EasingMockPsdPort(PsdPort):
    """Mocks loading a PSD by creating layers for each easing type."""

    def __init__(self, layers_config: list[dict[str, Any]] | None = None):
        self.layers_config = layers_config or LAYERS_CONFIG

    def load(self, file_path: str) -> WorldEntity:
        layers = []
        for cfg in self.layers_config:
            layer = MockGrid(
                uid=cfg["id"],
                color=cfg["color"],
                x=cfg["position"][0],
                y=cfg["position"][1],
                w=cfg["size"][0],
                h=cfg["size"][1],
                z=cfg["z_index"],
                label=cfg.get("label", cfg["id"]),
            )
            layers.append(layer)

        scene = SceneEntity()
        for layer in layers:
            scene.calculate_add_layer(layer)

        world = WorldEntity(SCENE_WIDTH, SCENE_HEIGHT, scene=scene)
        world.source_path = Path(file_path)
        return world

    def can_load(self, file_path: str) -> bool:
        return True

    def get_metadata(self, file_path: str) -> dict[str, Any]:
        return {"width": SCENE_WIDTH, "height": SCENE_HEIGHT}

"""
Module: data_config_scenes.py

Tujuan:
    Menyediakan kumpulan konfigurasi scene untuk beberapa test case dalam skenario multi-brush s11.

Masalah:
    Multiple test case yang masing-masing mendefinisikan scene berbeda mempersulit manajemen test data.

Solusi:
    Mendefinisikan dictionary konfigurasi scene yang dapat di-parametrize oleh pytest.
"""

from .data_config_actions import ACTIONS_CONFIG
from .data_config_layers import LAYERS_CONFIG
from .data_config_scene import SCENE_SETTINGS

__all__ = ["ACTIONS_CONFIG", "LAYERS_CONFIG", "SCENE_SETTINGS"]

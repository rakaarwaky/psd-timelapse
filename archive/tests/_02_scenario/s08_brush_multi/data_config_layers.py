"""
Module: data_config_layers.py

Tujuan:
    Menyediakan konfigurasi layer (bounds, z-index, name) untuk skenario multi-brush s11.

Masalah:
    Konfigurasi layer yang tersebar di test file tidak konsisten dan sulit di-maintain.

Solusi:
    Mendefinisikan list konfigurasi layer terpusat yang digunakan oleh semua test s11.
"""

from tests._00_foundation.domain_imports import (
    Vector2,
)  # (Name, Color, Width, Height, X, Y, Z-Index)

LAYERS_CONFIG = [
    {
        "id": "GreenRect",
        "color": (100, 255, 100, 255),
        "size": (300, 400),
        "position": (250, 300),  # Center position
        "z_index": 0,
        "target_pos": Vector2(250, 300),
    },
    {
        "id": "YellowBox",
        "color": (255, 255, 100, 255),
        "size": (200, 200),
        "position": (550, 200),  # Center position
        "z_index": 1,
        "target_pos": Vector2(550, 200),
    },
    {
        "id": "MagentaBox",
        "color": (255, 100, 255, 255),
        "size": (200, 150),
        "position": (550, 425),  # Center position
        "z_index": 2,
        "target_pos": Vector2(550, 425),
    },
]

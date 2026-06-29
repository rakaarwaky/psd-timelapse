"""
Module: inspect_layer_entity.py

Tujuan:
    Menyediakan utilitas inspeksi layer entity untuk compositing.

Masalah:
    Compositor masih mengakses property layer secara langsung
    tanpa utility tersentral yang memakai kontrak LayerEntity.

Solusi:
    LayerEntityInspector memakai LayerEntity taxonomy untuk
    menyediakan query utility yang dibutuhkan compositing.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    LayerEntity,
)
from src.core._02_capabilities._05_system.system_protocol import layer_to_dto


def get_layer_area(layer: LayerEntity) -> float:
    """Hitung luas area layer dalam pixel."""
    return layer.area


def is_small_layer(layer: LayerEntity, threshold: int = 100) -> bool:
    """Cek apakah layer terlalu kecil untuk di-render."""
    return layer.is_small(threshold)


def is_large_layer(layer: LayerEntity, threshold: int = 500) -> bool:
    """Cek apakah layer termasuk layer besar."""
    return layer.is_large(threshold)


def layer_to_render_dict(layer: LayerEntity) -> dict:
    """Konversi LayerEntity ke dict yang siap digunakan compositor."""
    return layer_to_dto(layer)


__all__ = [
    "get_layer_area",
    "is_small_layer",
    "is_large_layer",
    "layer_to_render_dict",
]

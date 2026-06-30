"""
Module: resolve_layer_ordering.py

Tujuan:
    Menstandarkan urutan kedalaman layer untuk compositing.

Masalah:
    Prioritas layer masih campur int mentah dan aturan lokal,
    tanpa kontrak domain ZIndex yang terpusat.

Solusi:
    LayerOrderingService memakai ZIndex value object dari taxonomy
    sebagai satu-satunya sumber kedalaman layer, dan menyediakan
    sorting utility untuk compositing pipeline.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    ZIndex,
)


def assign_z_index(layer_name: str, raw_index: int) -> ZIndex:
    """
    Bungkus raw int menjadi ZIndex taxonomy.
    """
    return ZIndex(value=raw_index)


def sort_layers_by_depth(
    layers: list[tuple[str, ZIndex]],
    reverse: bool = False,
) -> list[tuple[str, ZIndex]]:
    """
    Urutkan layer berdasarkan ZIndex.
    Default: ascending (layer terbawah dulu untuk painter's algorithm).
    reverse=True: descending (layer teratas dulu).
    """
    return sorted(layers, key=lambda item: item[1].value, reverse=reverse)


def is_above(a: ZIndex, b: ZIndex) -> bool:
    """Cek apakah layer A di atas layer B."""
    return a.value > b.value


__all__ = ["assign_z_index", "sort_layers_by_depth", "is_above"]

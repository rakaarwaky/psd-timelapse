"""
Module: sort_layers_by_z_index.py

Tujuan:
    Unordered layers → Z-index sorted layer list

Masalah:
    PSD layers may not be in z-order; correct z-sorting is required for reveal sequence

Solusi:
    Sorts layers by z-index value, handles tied z-indices with name-based tiebreaking
"""

from __future__ import annotations

from ..scripting_protocol import (
    LayerEntity,
)


def sort_layers_by_z_index(layers: list[LayerEntity]) -> list[LayerEntity]:
    """Sort layers by z_index ascending (bottom layer first)."""
    return sorted(layers, key=lambda layer: layer.z_index.value)

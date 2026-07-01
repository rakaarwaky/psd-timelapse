"""
Module: factory_layers.py

Tujuan:
    Menyediakan factory function untuk membuat ListLayerEntity dan LayerEntity mock yang digunakan secara luas di seluruh test suite.

Masalah:
    Duplikasi pembuatan mock layer di setiap test menyebabkan inkonsistensi dan mempersulit penambahan field baru ke LayerEntity.

Solusi:
    Factory function terpusat yang mengekspos API sederhana (make_layer, make_layer_list) dengan default yang sensible.
"""

from typing import Any


def create_mock_layer(
    layer_id: str,
    name: str,
    x: int = 0,
    y: int = 0,
    width: int = 100,
    height: int = 100,
    z_index: int = 0,
    visible: bool = True,
) -> Any:
    """Create a mock LayerEntity from parameters."""
    try:
        from tests._00_foundation.domain_imports import (  # noqa: PLC0415
            LayerEntity,
            Rect,
        )

        return LayerEntity(
            id=layer_id,
            name=name,
            z_index=z_index,
            visible=visible,
            bounds=Rect(x, y, width, height),
        )
    except ImportError:
        return None


def create_mock_layers(count: int = 1) -> list[Any]:
    """Create a list of mock layers."""
    layers = []
    for i in range(count):
        layers.append(
            create_mock_layer(
                layer_id=f"layer_{i}",
                name=f"Layer {i}",
                x=i * 10,
                y=i * 10,
                width=100,
                height=100,
                z_index=i,
            )
        )
    return layers

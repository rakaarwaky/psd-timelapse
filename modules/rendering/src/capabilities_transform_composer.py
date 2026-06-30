"""
Module: compose_transform.py

Tujuan:
    Menyatukan matrix/transform state antar animator dan rendering.

Masalah:
    State transform tersebar di entity concern dan util lokal,
    tanpa satu titik komposisi yang memakai Transform2D taxonomy.

Solusi:
    TransformComposer menyusun rantai Transform2D dari taxonomy,
    memungkinkan parent → child chaining dan inverse calculation
    untuk coordinate mapping antara layer-space dan canvas-space.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    Point2D,
    Transform2D,
)


def compose_transforms(parent: Transform2D, child: Transform2D) -> Transform2D:
    """
    Gabungkan transform parent dan child (parent * child).
    Hasilnya adalah transform efektif dari local-space child
    ke world-space.
    """
    return parent.combine(child)


def chain_transforms(transforms: list[Transform2D]) -> Transform2D:
    """
    Chain urutan transforms secara berurutan.
    Dimulai dari identity, lalu meng-apply setiap transform.
    """
    result = Transform2D.identity()
    for t in transforms:
        result = result.combine(t)
    return result


def world_to_local(
    world_point: Point2D,
    layer_transform: Transform2D,
) -> Point2D:
    """Konversi titik world-space ke local-space layer."""
    return layer_transform.apply_inverse(world_point)


def local_to_world(
    local_point: Point2D,
    layer_transform: Transform2D,
) -> Point2D:
    """Konversi titik local-space ke world-space."""
    return layer_transform.apply(local_point)


__all__ = [
    "compose_transforms",
    "chain_transforms",
    "world_to_local",
    "local_to_world",
]

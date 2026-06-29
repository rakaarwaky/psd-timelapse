"""
Module: analyze_hierarchy.py

Tujuan:
    Menyimpan hasil analisis hierarki layer untuk scripting.

Masalah:
    Hasil hierarchy parsing masih berupa dict bebas tanpa
    kontrak domain yang memakai taxonomy result types.

Solusi:
    HierarchyAnalysisService memakai ResultBox/Validation dari
    taxonomy hierarchy_result untuk mengembalikan hasil analisis
    layer hierarchy dengan error handling domain yang konsisten.
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    Err,
    Ok,
    ResultBox,
)


def analyze_layer_hierarchy(
    layers: list[dict],
) -> ResultBox:
    """
    Analisis hierarki layer dari PSD parse result.
    Kembalikan Ok dengan summary atau Err dengan pesan error.
    """

    if not layers:
        return Err("No layers found in document")

    root_layers = [layer for layer in layers if layer.get("parent_id") is None]
    child_layers = [layer for layer in layers if layer.get("parent_id") is not None]

    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        HierarchyResult,
    )

    return Ok(
        HierarchyResult(
            total_layers=len(layers),
            root_layers=len(root_layers),
            child_layers=len(child_layers),
            max_depth=_calculate_max_depth(layers),
        )
    )


def _calculate_max_depth(layers: list[dict]) -> int:
    """Hitung kedalaman maksimum hierarki."""
    if not layers:
        return 0
    parents = {layer.get("id"): layer.get("parent_id") for layer in layers}
    max_depth = 0
    for layer_id in parents:
        depth = 0
        current = layer_id
        while parents.get(current) is not None:
            depth += 1
            current = parents[current]
        max_depth = max(max_depth, depth)
    return max_depth + 1


__all__ = ["analyze_layer_hierarchy"]

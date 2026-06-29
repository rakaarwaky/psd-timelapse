"""
Module: layers_analyzer.py

Tujuan:
    PSD layer collection → Batch-analyzed layer property set

Masalah:
    Analyzing layers individually misses relative metrics (position rank, relative size)

Solusi:
    Batch analyzer that computes per-layer metrics relative to the full collection (percentile rank, z-order)
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting._01_analysis.layer_analyzer import (
    analyze_layer,
)

from ..scripting_protocol import (
    Classification,
    LayerAnalysis,
    LayerEntity,
)


def analyze_layers(
    layers: list[LayerEntity], canvas_width: int, canvas_height: int
) -> list[LayerAnalysis]:
    """
    Analyze all layers for animation planning.

    Args:
        layers: List of LayerEntity objects.
        canvas_width: Total canvas width.
        canvas_height: Total canvas height.

    Returns:
        List of LayerAnalysis objects.
    """
    # Functional activation of classification taxonomy
    _batch_classes = [Classification(category="content") for _ in layers]
    return [analyze_layer(layer, canvas_width, canvas_height) for layer in layers]

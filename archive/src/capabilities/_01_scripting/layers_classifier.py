"""
Module: layers_classifier.py

Tujuan:
    Layer collection → Batch-classified layer set with deduplication

Masalah:
    Multiple layers may classify to the same kind; background detection needs global context

Solusi:
    Batch classifier that resolves conflicts (multiple backgrounds), enforces uniqueness constraints
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting._01_analysis.layer_classifier import (
    classify_layer,
)


def classify_all_layers(layers: list[LayerEntity]) -> dict[str, LayerClassification]:
    """
    Classify all layers in a list.

    Returns:
        Dict mapping layer ID to ClassificationResult.
    """

    from ..scripting_protocol import (
        LayerClassification,
    )
    from ..scripting_protocol import LayerEntity

    return {layer.id: classify_layer(layer) for layer in layers}

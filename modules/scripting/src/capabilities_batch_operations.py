"""
Batch Operations Module

Combines: layers_classifier, layers_analyzer

Responsibilities:
- Layer collection → Batch-classified layer set
- Layer collection → Batch-analyzed layer property set
"""

from __future__ import annotations

from .capabilities_layer_analyzer import analyze_layer
from .capabilities_layer_classifier import classify_layer
from ..scripting_protocol import (
    Classification,
    LayerAnalysis,
    LayerClassification,
    LayerEntity,
)


# --- Batch Classifier ---


def classify_all_layers(layers: list[LayerEntity]) -> dict[str, LayerClassification]:
    """
    Classify all layers in a list.

    Returns:
        Dict mapping layer ID to ClassificationResult.
    """
    return {layer.id: classify_layer(layer) for layer in layers}


# --- Batch Analyzer ---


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

"""
File: layer_classifier_protocol.py

Tujuan:
    Provides a concrete layer classification implementation matching LayerClassifierProtocol.

Masalah:
    The ScriptDirector needs to convert raw PSD layers into domain-specific ClassificationResult
    objects such as Background, Subjects, Overlays, and Text based on PSD layer properties.

Solusi:
    Implement classify_layer replacing the stub definition.
"""

from .taxonomy_scripting_vo import LayerNameVO, ClassificationReasonVO
from .taxonomy_scripting_error import LayerClassificationError
from ..scripting_protocol import (
    ClassificationResult,
    LayerEntity,
)


def classify_layer(layer: LayerEntity) -> ClassificationResult:
    """Classifies a generic PSD layer into a domain semantic category based on hints."""
    name = layer.name.lower()
    parent_name = (
        layer.parent.lower() if hasattr(layer, "parent") and layer.parent else ""
    )

    # Check for text elements
    if "text" in name or "copy" in name or getattr(layer, "text", None):
        return ClassificationResult.TEXT

    # Check for structural overlays
    if (
        "overlay" in name
        or "ui" in name
        or "gui" in name
        or "layout" in name
        or parent_name == "ui"
    ):
        return ClassificationResult.OVERLAY

    # Check for background
    if "bg" in name or "background" in name or parent_name == "bg":
        return ClassificationResult.BACKGROUND

    # Check for sketch artifacts
    if "sketch" in name or "draft" in name or "rough" in name:
        return ClassificationResult.SKETCH

    # Default to subject / active rendering item
    return ClassificationResult.SUBJECT

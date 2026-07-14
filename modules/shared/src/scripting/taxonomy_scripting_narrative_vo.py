"""Shared scripting narrative value objects.

Lightweight taxonomy symbols used by scripting capabilities for layer
orientation analysis and narrative classification results.

``LayerClassification`` is a type alias used only in a return annotation of
``classify_all_layers`` (which yields ``ClassificationResult`` instances from
the scripting contract module); it is aliased to ``object`` here to avoid a
shared-to-scripting dependency.
"""

from enum import StrEnum


class Orientation(StrEnum):
    """Spatial orientation of a layer's coverage rectangle."""

    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    SQUARE = "square"


class PathDirection(StrEnum):
    """Reveal path direction used by timeline planning."""

    AUTO = "auto"
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


class ActionHint(StrEnum):
    """Optional per-layer reveal hint supplied by the PSD author."""

    NONE = "none"
    BRUSH = "brush"
    DRAG = "drag"
    FADE = "fade"


LayerClassification = object


__all__ = [
    "LayerClassification",
    "Orientation",
    "PathDirection",
    "ActionHint",
]

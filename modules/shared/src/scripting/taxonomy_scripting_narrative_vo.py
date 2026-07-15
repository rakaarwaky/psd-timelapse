"""
Purpose: Shared scripting narrative value objects — orientation, path direction, and classification results.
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

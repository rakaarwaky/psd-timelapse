"""Shared scripting narrative value objects.

Lightweight taxonomy symbols used by scripting capabilities for layer
orientation analysis and narrative classification results.

Note: ``LayerClassification`` is a type alias for the contract's
``ClassificationResult`` because ``classify_all_layers`` returns a mapping of
``ClassificationResult`` instances.
"""

from enum import StrEnum
from typing import TYPE_CHECKING

from modules.shared.src.scripting.contract_scripting_protocol import (
    ClassificationResult,
)

if TYPE_CHECKING:
    from typing import TypeAlias

    LayerClassification: TypeAlias = ClassificationResult
else:
    LayerClassification = ClassificationResult


class Orientation(StrEnum):
    """Spatial orientation of a layer's coverage rectangle."""

    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    SQUARE = "square"


class PathDirection(StrEnum):
    """Reveal path direction used by timeline planning."""

    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"


__all__ = [
    "LayerClassification",
    "Orientation",
    "PathDirection",
]

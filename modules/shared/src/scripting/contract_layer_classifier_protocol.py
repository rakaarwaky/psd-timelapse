# PURPOSE: Protocol for classifying PSD layer types

from typing import Any, Protocol, runtime_checkable

from ..common.taxonomy_common_types import ContentType
from ..common.taxonomy_layer_entity import VisualLayer


@runtime_checkable
class LayerClassifierProtocol(Protocol):
    """Protocol for classifying layers."""

    def __call__(self, layer: VisualLayer) -> Any: ...

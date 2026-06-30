"""
Module: layer_state_iteration.py

Tujuan:
    Timeline + frame number → Layer states for current frame

Masalah:
    Need to efficiently iterate layer animation states at a specific frame number

Solusi:
    Iterates the timeline to extract LayerAnimState for each visible layer at the given frame
"""

from __future__ import annotations
from typing import Any, TYPE_CHECKING
from collections.abc import Iterator, Callable

if TYPE_CHECKING:
    from ..rendering_protocol import LayerEntity
else:
    LayerEntity = Any

# Define a protocol for the iterate_layer_states function signature
IterateLayerStatesFunction = Callable[
    [LayerEntity, dict[str, Any], Any],  # layer, timeline_info, controller
    Iterator[Any],  # Returns frame data iterator
]


def _exports():
    return ["IterateLayerStatesFunction"]


__all__ = _exports()

"""
Module: agent_compositor.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_02_agents/agent_compositor` sebagai bagian taxonomy pada area `_05_contracts/_02_agents`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_02_agents/agent_compositor` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_02_agents`.

Solusi:
    Mendefinisikan `Compositor` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_02_agents/agent_compositor.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable
from abc import abstractmethod

from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    ResultBox,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.visual import BlendMode

# Re-export CachedLayer from canonical source
from src.core._01_taxonomy._01_value_objects._12_compositor.cached_layer_value import (
    CachedLayer,
)

# Re-export CompositeFrame from canonical source
from src.core._01_taxonomy._01_value_objects._03_spatial.compositor_value import (
    CompositeFrame,
)


@runtime_checkable
class Compositor(Protocol):
    """
    Role: The Visual Assembler
    Responsibility: Combines layers, applies blend modes, manages
    visual hierarchy, and produces the final composite image.
    """

    @abstractmethod
    def composite_layers(self, layer_ids: list[str]) -> ResultBox:
        """Merge multiple layers into a single composite."""
        ...

    @abstractmethod
    def set_blend_mode(self, layer_id: str, mode: BlendMode) -> ResultBox:
        """Apply a blend mode to a specific layer."""
        ...

    @abstractmethod
    def reorder_layer(self, layer_id: str, new_index: int) -> ResultBox:
        """Move a layer to a new position in the stack."""
        ...

    @abstractmethod
    def flatten(self) -> ResultBox:
        """Flatten all visible layers into a single output."""
        ...


__all__ = ["Compositor", "CachedLayer", "CompositeFrame"]

CompositorAgent = Compositor
__all__.append("CompositorAgent")

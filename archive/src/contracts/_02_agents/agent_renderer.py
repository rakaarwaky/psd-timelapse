"""
Module: agent_renderer.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_02_agents/agent_renderer` sebagai bagian taxonomy pada area `_05_contracts/_02_agents`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_02_agents/agent_renderer` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_02_agents`.

Solusi:
    Mendefinisikan `Renderer` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_02_agents/agent_renderer.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable
from abc import abstractmethod

from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    ResultBox,
)
from src.core._01_taxonomy._01_value_objects._02_visual.resolution_value import (
    Resolution,
)


@runtime_checkable
class Renderer(Protocol):
    """
    Role: The Image Generator
    Responsibility: Converts scene descriptions into pixel data,
    handles GPU/CPU rendering pipelines, and produces final frames.
    """

    @abstractmethod
    def render_frame(self, frame_index: int, resolution: Resolution) -> ResultBox:
        """Render a single frame at the specified resolution."""
        ...

    @abstractmethod
    def render_sequence(
        self,
        start_frame: int,
        end_frame: int,
        resolution: Resolution,
    ) -> ResultBox:
        """Render a sequence of frames."""
        ...

    @abstractmethod
    def cancel_render(self) -> ResultBox:
        """Abort the current rendering operation."""
        ...

    @abstractmethod
    def get_render_progress(self) -> float:
        """Return current render progress as 0.0 to 1.0."""
        ...

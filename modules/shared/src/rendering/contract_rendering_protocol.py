# PURPOSE: Agent-level protocol for rendering orchestrator

from typing import Protocol, runtime_checkable
from abc import abstractmethod

from ..common.taxonomy_common_constant import ResultBox, Resolution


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

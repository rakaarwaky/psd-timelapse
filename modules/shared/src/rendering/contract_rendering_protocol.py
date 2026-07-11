# PURPOSE: Inbound protocol for rendering orchestrator


from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ResultBox, Resolution, ScalarVO


class RendererProtocol(ABC):
    """Inbound protocol: orchestrates multi-frame rendering operations."""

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
    def get_render_progress(self) -> ScalarVO:
        """Return current render progress as 0.0 to 1.0."""
        ...

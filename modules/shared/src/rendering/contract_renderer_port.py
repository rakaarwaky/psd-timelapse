# PURPOSE: Outbound port for single-frame rendering


from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ResultBox, Resolution


class RendererPort(ABC):
    """Outbound port: renders a single frame to pixel data."""

    @abstractmethod
    def render_frame(self, frame_index: int, resolution: Resolution) -> ResultBox:
        """Render a single frame at the specified resolution."""
        ...

# PURPOSE: Outbound port for single-frame rendering

from typing import Protocol, runtime_checkable
from abc import abstractmethod

from ..common.taxonomy_common_vo import ResultBox, Resolution


@runtime_checkable
class RendererPort(Protocol):
    """Outbound port: renders a single frame to pixel data."""

    @abstractmethod
    def render_frame(self, frame_index: int, resolution: Resolution) -> ResultBox:
        """Render a single frame at the specified resolution."""
        ...

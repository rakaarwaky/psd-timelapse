"""
Purpose: Inbound protocol interfaces for compositor capabilities.

Protocols define the abstract interface that capability classes must implement.
Each protocol is in its own file following the contract_*_protocol.py naming convention.
"""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import FrameNumber, ToggleVO, Resolution


class CompositorAgent(ABC):
    """Protocol for compositor agent orchestration."""

    @abstractmethod
    def compose(self, resolution: Resolution) -> ToggleVO: ...

    @abstractmethod
    def render_frame(self, frame_index: FrameNumber) -> ToggleVO: ...

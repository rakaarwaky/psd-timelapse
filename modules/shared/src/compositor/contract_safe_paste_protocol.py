"""
Purpose: Contract (port) for safe image pasting used by composition capabilities.
"""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ToggleVO, ImageBufferVO


class SafePasteProtocol(ABC):
    """Abstraction for clipped, alpha-aware image pasting."""

    @staticmethod
    @abstractmethod
    def safe_paste(dest: ImageBufferVO, source: ImageBufferVO, x: int, y: int) -> ToggleVO: ...

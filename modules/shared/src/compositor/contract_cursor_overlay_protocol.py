"""Protocol for cursor overlay capability."""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO, ToggleVO


class CursorOverlayProtocol(ABC):
    """Creates cursor overlays and renders cursor data."""

    @staticmethod
    @abstractmethod
    def create(cursor_type: str, x: ScalarVO, y: ScalarVO, color: str, opacity: ScalarVO) -> ToggleVO: ...

    @staticmethod
    @abstractmethod
    def from_brush_data(cursor_type: str, size: ScalarVO) -> dict: ...

    @staticmethod
    @abstractmethod
    def is_visible(cursor_type: str) -> ToggleVO: ...

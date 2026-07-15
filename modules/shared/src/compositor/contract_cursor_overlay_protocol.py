"""Protocol for cursor overlay capability."""

from abc import ABC, abstractmethod
from typing import Any

from ..common.taxonomy_common_vo import ScalarVO


class CursorOverlayProtocol(ABC):
    """Creates cursor overlays and renders cursor data."""

    @staticmethod
    @abstractmethod
    def create(cursor_type: Any = None, position: tuple = (0, 0), color: str = "#FFFFFF", opacity: float = 0.8) -> Any: ...

    @staticmethod
    @abstractmethod
    def from_brush_data(cursor: Any) -> dict: ...

    @staticmethod
    @abstractmethod
    def is_visible(cursor: Any) -> bool: ...

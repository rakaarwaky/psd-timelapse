"""Protocol for cursor overlay capability."""

from abc import ABC, abstractmethod
from collections.abc import Mapping

from ..animator.taxonomy_animator_domain_vo import BrushCursorData
from ..animator.taxonomy_animator_vo import CursorType
from ..common.taxonomy_common_vo import ColorTuple, ScalarVO, ToggleVO


class CursorOverlayProtocol(ABC):
    """Creates cursor overlays and renders cursor data."""

    @staticmethod
    @abstractmethod
    def create(
        cursor_type: CursorType,
        x: ScalarVO,
        y: ScalarVO,
        color: ColorTuple,
        opacity: ScalarVO,
    ) -> ToggleVO: ...

    @staticmethod
    @abstractmethod
    def from_brush_data(cursor: BrushCursorData) -> Mapping[str, object]: ...

    @staticmethod
    @abstractmethod
    def is_visible(cursor: BrushCursorData) -> ToggleVO: ...

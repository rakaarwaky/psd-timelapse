# PURPOSE: Protocol for position resolution

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import AnchorPoint, Rect
from ..animator.taxonomy_animator_vo import BrushSize
from ..common.taxonomy_common_vo import ScalarVO, Vector2


class PositionResolverProtocol(ABC):
    """Outbound port for start/end position and direction resolution."""

    @staticmethod
    @abstractmethod
    def calculate_start_end_positions(
        layer_bounds: Rect,
        brush_size: BrushSize,
    ) -> tuple[Vector2, Vector2]: ...

    @staticmethod
    @abstractmethod
    def resolve_direction(raw: str) -> object: ...

    @staticmethod
    @abstractmethod
    def get_motion_vector(direction: object) -> tuple[float, float]: ...

    @staticmethod
    @abstractmethod
    def resolve_anchor_to_pixels(
        anchor: AnchorPoint,
        layer_width: ScalarVO,
        layer_height: ScalarVO,
    ) -> tuple[float, float]: ...

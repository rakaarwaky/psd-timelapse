# PURPOSE: Protocol for position resolution

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import AnchorPoint, Rect
from ..common.taxonomy_common_vo import Vector2
from ..scripting.taxonomy_scripting_narrative_vo import ActionHint
from ..scripting.taxonomy_scripting_psd_vo import DirectionVO


class PositionResolverProtocol(ABC):
    """Outbound port for start/end position and direction resolution."""

    @staticmethod
    @abstractmethod
    def calculate_start_end_positions(
        layer_bounds: Rect, brush_size: float
    ) -> tuple[Vector2, Vector2]: ...

    @staticmethod
    @abstractmethod
    def resolve_direction(raw: str) -> DirectionVO: ...

    @staticmethod
    @abstractmethod
    def is_primary_axis(direction: DirectionVO) -> bool: ...

    @staticmethod
    @abstractmethod
    def get_motion_vector(direction: DirectionVO) -> tuple[float, float]: ...

    @staticmethod
    @abstractmethod
    def resolve_anchor_to_pixels(
        anchor: AnchorPoint,
        layer_width: float,
        layer_height: float,
    ) -> tuple[float, float]: ...

    @staticmethod
    @abstractmethod
    def should_force_drag(hint: ActionHint) -> bool: ...

    @staticmethod
    @abstractmethod
    def should_force_brush(hint: ActionHint) -> bool: ...

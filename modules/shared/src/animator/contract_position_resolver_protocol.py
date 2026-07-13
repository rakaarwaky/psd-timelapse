# PURPOSE: Protocol mirroring PositionResolver (all methods, public + helpers).

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_domain_vo import AnchorPoint, Rect
from modules.shared.src.animator.taxonomy_animator_vo import LayoutDirection
from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import ActionHint


class PositionResolverProtocol(ABC):
    """Contract protocol for PositionResolver; every capability method has a matching abstract method."""

    @staticmethod
    @abstractmethod
    def calculate_start_end_positions(layer_bounds: Rect, brush_size: float) -> tuple[Vector2, Vector2]: ...

    @staticmethod
    @abstractmethod
    def resolve_direction(raw: str) -> LayoutDirection: ...

    @staticmethod
    @abstractmethod
    def is_primary_axis(direction: LayoutDirection) -> bool: ...

    @staticmethod
    @abstractmethod
    def get_motion_vector(direction: LayoutDirection) -> tuple[float, float]: ...

    @staticmethod
    @abstractmethod
    def resolve_anchor_to_pixels(anchor: AnchorPoint, layer_width: float, layer_height: float) -> tuple[float, float]: ...

    @staticmethod
    @abstractmethod
    def should_force_drag(hint: ActionHint) -> bool: ...

    @staticmethod
    @abstractmethod
    def should_force_brush(hint: ActionHint) -> bool: ...

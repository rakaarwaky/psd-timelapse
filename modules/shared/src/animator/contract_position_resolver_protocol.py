# PURPOSE: Protocol for position resolution

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import CountVO, ToggleVO, Vector2
from ..scripting.taxonomy_scripting_psd_vo import DirectionVO


class PositionResolverProtocol(ABC):
    """Outbound port for start/end position and direction resolution."""

    @abstractmethod
    def calculate_start_end_positions(
        self, target: Vector2, viewport_width: CountVO, viewport_height: CountVO
    ) -> tuple[Vector2, Vector2]: ...

    @abstractmethod
    def resolve_direction(self, target: Vector2) -> DirectionVO: ...

    @abstractmethod
    def is_primary_axis(self, target: Vector2) -> ToggleVO: ...

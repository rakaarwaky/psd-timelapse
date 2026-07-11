# PURPOSE: Port for evaluating cubic Bézier curves.

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import Vector2


class CubicBezierPort(ABC):
    """Outbound port for cubic Bézier evaluation."""

    @abstractmethod
    def cubic_bezier(
        self,
        p0: Vector2,
        p1: Vector2,
        p2: Vector2,
        p3: Vector2,
        t: float,
    ) -> Vector2: ...

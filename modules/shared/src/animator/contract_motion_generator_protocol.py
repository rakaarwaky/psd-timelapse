# PURPOSE: Protocol for motion generation

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import AnimationPath, Vector2


class MotionGeneratorProtocol(ABC):
    """Outbound port for linear and quadratic motion path generation."""

    @abstractmethod
    def generate_motion(
        self, start: Vector2, end: Vector2, duration: float
    ) -> AnimationPath: ...

    @abstractmethod
    def generate_quadratic_motion(
        self, start: Vector2, control: Vector2, end: Vector2, duration: float
    ) -> AnimationPath: ...

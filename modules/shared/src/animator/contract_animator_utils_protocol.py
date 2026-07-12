# PURPOSE: Abstract interface for the shared animator utility service.
#
# This is a CONTRACT (interface only) — it declares the signatures the
# animator utility service must satisfy. It contains NO implementations.
# The concrete implementation lives in the capability layer
# (capabilities_animator_utils.AnimatorUtils). Consumers (other capabilities,
# the agent, infrastructure) import this protocol and receive the concrete
# instance via dependency injection from the orchestrator — they never import
# the concrete capability class (AES201).
#
# Imports ONLY from the taxonomy layer (allowed contract-layer dependency).

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import Vector2


class AnimatorUtilsProtocol(ABC):
    """Interface for stateless animator helper utilities."""

    @staticmethod
    @abstractmethod
    def interpolate_linear(start: Vector2, end: Vector2, t: float) -> tuple:
        ...

    @staticmethod
    @abstractmethod
    def calculate_start_end_positions(
        layer_bounds: object, brush_size: float
    ) -> tuple:
        ...

    @staticmethod
    @abstractmethod
    def interpolate_path(path: object, progress: float) -> object:
        ...

    @staticmethod
    @abstractmethod
    def generate_motion(
        start: Vector2, end: Vector2, duration: float, segments: int = 600
    ) -> object:
        ...

    @staticmethod
    @abstractmethod
    def generate_quadratic_motion(
        start: Vector2,
        control: Vector2,
        end: Vector2,
        duration: float,
        segments: int = 600,
    ) -> object:
        ...

    @staticmethod
    @abstractmethod
    def to_dto(obj: object) -> dict:
        ...


class AnimRNGProtocol(ABC):
    """Interface for the deterministic animator RNG helper."""

    @abstractmethod
    def random(self) -> object:
        ...

    @abstractmethod
    def uniform(self, a: object, b: object) -> object:
        ...

    @abstractmethod
    def gauss(self, mu: float = 0.0, sigma: float = 1.0) -> float:
        ...

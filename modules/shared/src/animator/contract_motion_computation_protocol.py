# PURPOSE: Protocol for motion computation capabilities.

from abc import ABC, abstractmethod
from typing import List

from modules.shared.src.scripting.taxonomy_scripting_document_vo import Point2D


class MotionComputationProtocol(ABC):
    """Protocol for motion computation capabilities."""

    @staticmethod
    @abstractmethod
    def calculate_centroid(points: List[Point2D]) -> Point2D: ...

    @staticmethod
    @abstractmethod
    def calculate_coverage(area: float, canvas_area: float) -> float: ...

    @staticmethod
    @abstractmethod
    def calculate_timestamp(frame: int, fps: int) -> float: ...

    @staticmethod
    @abstractmethod
    def resolve_action_hint(coverage: float) -> object: ...

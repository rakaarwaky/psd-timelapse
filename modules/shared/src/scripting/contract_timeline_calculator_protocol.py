from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_common_vo import Duration
from modules.shared.src.scripting.taxonomy_scripting_vo import RevealStyleVO


class ITimelineCalculatorProtocol(ABC):
    """Contract for calculating sequential timing (FR-003)."""

    @staticmethod
    @abstractmethod
    def calculate_duration(reveal_style: RevealStyleVO) -> Duration:
        """Calculate the sequential reveal duration based on animation type."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_clip_duration(reveal_style: RevealStyleVO) -> Duration:
        """Calculate the post-reveal silhouette clip duration internally."""
        ...

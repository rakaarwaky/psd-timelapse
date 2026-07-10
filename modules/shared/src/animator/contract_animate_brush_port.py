# PURPOSE: Port for executing brush animation logic

from abc import ABC, abstractmethod, abstractmethod

from ..common.taxonomy_common_vo import ScalarVO


class AnimateBrushProtocol(ABC):
    """Outbound port for brush animation execution."""

    @abstractmethod
    def __call__(self, state: object, progress: ScalarVO) -> None: ...

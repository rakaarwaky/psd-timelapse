"""Protocol for CPU render executor capability."""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ToggleVO


class CPURenderExecutorProtocol(ABC):
    """Executes CPU render loop: composite → effects → cursor → output."""

    @staticmethod
    @abstractmethod
    def execute(**kwargs) -> ToggleVO: ...

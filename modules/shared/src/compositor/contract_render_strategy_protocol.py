"""Protocol for render strategy capability."""

from abc import ABC, abstractmethod
from typing import Any

from ..common.taxonomy_common_vo import ToggleVO


class RenderStrategyProtocol(ABC):
    """Renders frames using a specific strategy (CPU, GPU, optimized)."""

    @abstractmethod
    def execute(self, context: Any, **kwargs: Any) -> str: ...

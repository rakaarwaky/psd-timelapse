"""Protocol for render pipeline capability."""

from abc import ABC, abstractmethod
from typing import Any

from ..common.taxonomy_common_vo import ToggleVO


class RenderPipelineProtocol(ABC):
    """Manages render pipeline lifecycle: wire, run, cancel, emit progress."""

    @abstractmethod
    def wire(self, **kwargs: Any) -> None: ...

    @abstractmethod
    def run(self) -> str: ...

    @abstractmethod
    def cancel(self) -> None: ...

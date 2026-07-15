"""Protocol for render pipeline capability."""

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import ToggleVO


class RenderPipelineProtocol(ABC):
    """Manages render pipeline lifecycle: wire, run, cancel, emit progress."""

    @abstractmethod
    def wire(self, **kwargs) -> ToggleVO: ...

    @abstractmethod
    def run(self) -> ToggleVO: ...

    @abstractmethod
    def cancel(self) -> ToggleVO: ...

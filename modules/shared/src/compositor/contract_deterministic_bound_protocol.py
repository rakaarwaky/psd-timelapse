# PURPOSE: Protocol for deterministic bound constraints

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import RenderLoopConfig, ScalarVO


class DeterministicBoundGuard(ABC):
    @abstractmethod
    def check(self, config: RenderLoopConfig) -> ScalarVO: ...

    @abstractmethod
    def enforce(self, config: RenderLoopConfig) -> None: ...

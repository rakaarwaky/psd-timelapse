from __future__ import annotations

from abc import ABC, abstractmethod, abstractmethod

# PURPOSE: Protocol for deterministic bound constraints



from ..common.taxonomy_common_vo import RenderLoopConfig


class DeterministicBoundGuard(ABC):
    @abstractmethod
    def check(self, config: RenderLoopConfig) -> bool: ...

    @abstractmethod
    def enforce(self, config: RenderLoopConfig) -> None: ...

from __future__ import annotations

from abc import ABC, abstractmethod

# PURPOSE: Protocol for deterministic bound constraints



from ..common.taxonomy_common_vo import RenderLoopConfig


class DeterministicBoundGuard(ABC):
    def check(self, config: RenderLoopConfig) -> bool: ...

    def enforce(self, config: RenderLoopConfig) -> None: ...

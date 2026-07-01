# PURPOSE: Protocol for deterministic bound constraints

from __future__ import annotations

from typing import Protocol, runtime_checkable

from modules.shared.src.common.taxonomy_common_vo import RenderLoopConfig


@runtime_checkable
class DeterministicBoundGuard(Protocol):
    def check(self, config: RenderLoopConfig) -> bool: ...

    def enforce(self, config: RenderLoopConfig) -> None: ...

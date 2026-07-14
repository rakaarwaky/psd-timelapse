"""Contract protocol for VisibilityChecker interface.

Tujuan:
    Decouple coordinate mapper from the visibility capability by
    providing a contract-layer protocol that declares the public
    surface of VisibilityChecker.

Masalah:
    Capability files import VisibilityChecker from another capability
    module (capability -> capability import).

Solusi:
    Minimal Protocol in the contract layer matching the actual
    static methods used by consumers.
"""

from __future__ import annotations

from typing import Any, Protocol


class VisibilityCheckerProtocol(Protocol):
    """Protocol matching VisibilityChecker's public interface."""

    @staticmethod
    def get_visible_world_rect(
        camera_get_visible_rect: Any, output_width: int, output_height: int
    ) -> Any: ...

    @staticmethod
    def is_visible(world_rect: Any, visible_world_rect: Any) -> bool: ...

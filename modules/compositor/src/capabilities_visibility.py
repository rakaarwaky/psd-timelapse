"""
Module: capabilities_visibility.py

Tujuan:
    Consolidated visibility and bounds calculation utilities.

Masalah:
    Viewport visibility logic needs centralized utilities.

Solusi:
    VisibilityChecker class with static methods for visibility checks.
"""

from __future__ import annotations

from typing import Any

from modules.shared.src.animator.taxonomy_animator_domain_vo import Rect


class VisibilityChecker:
    """Visibility and bounds calculation utilities."""

    # [Utility]
    @staticmethod
    def get_visible_world_rect(
        camera_get_visible_rect: Any,
        output_width: int,
        output_height: int,
    ) -> Rect:
        """Get the world-space rectangle currently visible."""
        return camera_get_visible_rect(output_width, output_height)  # type: ignore[no-any-return]

    # [Utility]
    @staticmethod
    def is_visible(world_rect: Rect, visible_world_rect: Rect) -> bool:
        """Check if a world-space rectangle is visible in the viewport."""
        return world_rect.intersects(visible_world_rect)

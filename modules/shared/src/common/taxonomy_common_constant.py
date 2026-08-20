"""Shared cross-feature constants used by compositor, scripting, animator, and cli."""

from typing import Final

# ── Resolution ──
DEFAULT_WIDTH: Final = 1080
DEFAULT_HEIGHT: Final = 1920

# ── Frame Rate ──
DEFAULT_FPS: Final = 30

__all__ = [
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_WIDTH",
]

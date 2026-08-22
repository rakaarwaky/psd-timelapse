"""Shared cross-feature constants used by compositor, scripting, animator, and cli."""

from typing import Final

# ── Resolution ──
DEFAULT_WIDTH: Final = 1080
DEFAULT_HEIGHT: Final = 1920

# ── Canvas Center (1920x1080) ──
CANVAS_CENTER_X: Final = 960.0
CANVAS_CENTER_Y: Final = 540.0

# ── Frame Rate ──
DEFAULT_FPS: Final = 30

__all__ = [
    "CANVAS_CENTER_X",
    "CANVAS_CENTER_Y",
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_WIDTH",
]

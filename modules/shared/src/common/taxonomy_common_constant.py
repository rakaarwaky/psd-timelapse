"""Shared cross-feature constants used by compositor, scripting, animator, and cli."""

from typing import Final

# ── Application Identity ──
APP_NAME: Final = "psd-timelapse"

# ── Resolution ──
DEFAULT_WIDTH: Final = 1080
DEFAULT_HEIGHT: Final = 1920
DEFAULT_OUTPUT_WIDTH: Final = 1080
DEFAULT_OUTPUT_HEIGHT: Final = 1920
VIDEO_WIDTH: Final = 1080
VIDEO_HEIGHT: Final = 1920
# Certified locked output spec (PRD §2.4); one source for width and height.
DEFAULT_OUTPUT_SIZE: Final[tuple[int, int]] = (
    DEFAULT_OUTPUT_WIDTH,
    DEFAULT_OUTPUT_HEIGHT,
)

# ── Canvas Center (1920x1080) ──
CANVAS_CENTER_X: Final = 960.0
CANVAS_CENTER_Y: Final = 540.0

# ── Frame Rate ──
DEFAULT_FPS: Final = 30
DEFAULT_FRAME_RATE: Final = 30.0
FPS: Final = 30.0

__all__ = [
    "APP_NAME",
    "CANVAS_CENTER_X",
    "CANVAS_CENTER_Y",
    "DEFAULT_FPS",
    "DEFAULT_FRAME_RATE",
    "DEFAULT_HEIGHT",
    "DEFAULT_OUTPUT_HEIGHT",
    "DEFAULT_OUTPUT_SIZE",
    "DEFAULT_OUTPUT_WIDTH",
    "DEFAULT_WIDTH",
    "FPS",
    "VIDEO_HEIGHT",
    "VIDEO_WIDTH",
]

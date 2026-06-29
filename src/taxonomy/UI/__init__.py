"""Goal: UI domain exports."""

from __future__ import annotations

from .UI_vo import (
    CursorStyle,
    CursorTrailPoint,
    OverlayType,
    OverlayAnchor,
    ColorTuple,
    OverlayContent,
    CursorConfig,
    TrailConfig,
    OverlayConfig,
)
from .UI_entity import CursorEntity, UIOverlayEntity, OverlayStack

__all__ = [
    # Value Objects
    "CursorStyle",
    "CursorTrailPoint",
    "OverlayType",
    "OverlayAnchor",
    "ColorTuple",
    "OverlayContent",
    "CursorConfig",
    "TrailConfig",
    "OverlayConfig",
    # Entities
    "CursorEntity",
    "UIOverlayEntity",
    "OverlayStack",
]

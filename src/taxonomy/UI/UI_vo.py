"""Goal: Cursor and overlay value objects — styles, anchors, content, trails."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional, Tuple

# Cross-domain imports (will be reorganized later)
from src.domain.Camera.Camera_vo import ViewportCoordinate
from src.domain.Animation.Animation_vo import FrameNumber


# ── Cursor Style ──


class CursorStyle(Enum):
    """Visual cursor style options."""

    DEFAULT = "default"
    HAND = "hand"
    BRUSH = "brush"
    TEXT = "text"
    CROSSHAIR = "crosshair"
    WAIT = "wait"

    @staticmethod
    def for_tool(tool_type: str) -> "CursorStyle":
        tool_map = {
            "brush": CursorStyle.BRUSH,
            "text": CursorStyle.TEXT,
            "move": CursorStyle.HAND,
            "crop": CursorStyle.CROSSHAIR,
        }
        return tool_map.get(tool_type, CursorStyle.DEFAULT)


# ── Cursor Trail Point ──


@dataclass(frozen=True)
class CursorTrailPoint:
    """Single point in the cursor trail history."""

    position: ViewportCoordinate
    frame: FrameNumber
    opacity: float = 1.0
    size: float = 1.0

    @property
    def is_faded(self) -> bool:
        return self.opacity < 0.3


# ── Overlay Type ──


class OverlayType(Enum):
    """Types of UI overlay elements for the output video."""

    LABEL = "label"
    PROGRESS_BAR = "progress_bar"
    WATERMARK = "watermark"
    ANNOTATION = "annotation"
    FRAME_COUNTER = "frame_counter"
    BRUSH_INDICATOR = "brush_indicator"
    CUSTOM = "custom"

    @property
    def is_overlay(self) -> bool:
        return self in (
            OverlayType.WATERMARK,
            OverlayType.PROGRESS_BAR,
            OverlayType.FRAME_COUNTER,
        )


# ── Overlay Anchor ──


class OverlayAnchor(Enum):
    """Position anchoring for overlays within the viewport."""

    TOP_LEFT = "top_left"
    TOP_CENTER = "top_center"
    TOP_RIGHT = "top_right"
    CENTER_LEFT = "center_left"
    CENTER = "center"
    CENTER_RIGHT = "center_right"
    BOTTOM_LEFT = "bottom_left"
    BOTTOM_CENTER = "bottom_center"
    BOTTOM_RIGHT = "bottom_right"

    @property
    def is_top(self) -> bool:
        return "top" in self.value

    @property
    def is_bottom(self) -> bool:
        return "bottom" in self.value

    @property
    def is_center_vertical(self) -> bool:
        return self == OverlayAnchor.CENTER

    def resolve_position(
        self,
        viewport_width: int,
        viewport_height: int,
        offset_x: int,
        offset_y: int,
        padding: int = 20,
    ) -> Tuple[int, int]:
        x_map = {
            OverlayAnchor.TOP_LEFT: padding,
            OverlayAnchor.CENTER_LEFT: padding,
            OverlayAnchor.BOTTOM_LEFT: padding,
            OverlayAnchor.TOP_CENTER: viewport_width // 2,
            OverlayAnchor.CENTER: viewport_width // 2,
            OverlayAnchor.BOTTOM_CENTER: viewport_width // 2,
            OverlayAnchor.TOP_RIGHT: viewport_width - padding,
            OverlayAnchor.CENTER_RIGHT: viewport_width - padding,
            OverlayAnchor.BOTTOM_RIGHT: viewport_width - padding,
        }
        y_map = {
            OverlayAnchor.TOP_LEFT: padding,
            OverlayAnchor.TOP_CENTER: padding,
            OverlayAnchor.TOP_RIGHT: padding,
            OverlayAnchor.CENTER_LEFT: viewport_height // 2,
            OverlayAnchor.CENTER: viewport_height // 2,
            OverlayAnchor.CENTER_RIGHT: viewport_height // 2,
            OverlayAnchor.BOTTOM_LEFT: viewport_height - padding,
            OverlayAnchor.BOTTOM_CENTER: viewport_height - padding,
            OverlayAnchor.BOTTOM_RIGHT: viewport_height - padding,
        }
        return (x_map.get(self, 0) + offset_x, y_map.get(self, 0) + offset_y)


# ── Color Tuple Type ──

ColorTuple = Tuple[int, int, int, int]


# ── Overlay Content ──


@dataclass(frozen=True)
class OverlayContent:
    """Content payload for a UI overlay."""

    text: str = ""
    font_size: int = 14
    color: ColorTuple = (255, 255, 255, 255)
    icon: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return not self.text and not self.icon


# ── Cursor Config ──


@dataclass(frozen=True)
class CursorConfig:
    """Default cursor configuration."""

    default_size: float = 16.0
    default_is_visible: bool = True
    default_is_active: bool = False


# ── Trail Config ──


@dataclass(frozen=True)
class TrailConfig:
    """Default cursor trail configuration."""

    max_length: int = 50
    fade_speed: float = 0.05
    min_opacity: float = 0.05

    @property
    def is_disabled(self) -> bool:
        return self.max_length <= 0 or self.fade_speed <= 0.0


# ── Overlay Config ──


@dataclass(frozen=True)
class OverlayConfig:
    """Default UI overlay configuration."""

    default_layer_order: int = 100
    viewport_padding: int = 20
    default_font_size: int = 14
    default_opacity: float = 1.0
    default_start_frame: int = 0
    default_end_frame: int = 0
    default_width: int = 0
    default_height: int = 0
    default_offset_x: int = 0
    default_offset_y: int = 0
    default_is_visible: bool = True
    default_is_persistent: bool = True

    @property
    def is_top_layer(self) -> bool:
        return self.default_layer_order >= 100


__all__ = [
    "CursorStyle",
    "CursorTrailPoint",
    "OverlayType",
    "OverlayAnchor",
    "ColorTuple",
    "OverlayContent",
    "CursorConfig",
    "TrailConfig",
    "OverlayConfig",
]

"""Base value objects: ZLayer, CompositionOrder, ContentType, CameraKeyframe, ToolType."""
"""Base value objects module (re-homed to respective feature domains)."""

from dataclasses import dataclass
from enum import Enum
__all__: list[str] = []

# ── Tool Type ──


class ToolType(Enum):
    """Virtual actor/cursor tool types."""

    DEFAULT_CURSOR = "default_cursor"
    BRUSH = "brush"
    ERASER = "eraser"
    PENCIL = "pencil"
    PEN = "pen"
    AIRBRUSH = "airbrush"
    HAND = "hand"
    ZOOM = "zoom"
    MOVE = "move"
    SELECT = "select"

    @property
    def is_painting_tool(self) -> bool:
        return self in (
            ToolType.BRUSH,
            ToolType.PENCIL,
            ToolType.PEN,
            ToolType.AIRBRUSH,
            ToolType.ERASER,
        )


# ── Content Type ──


class ContentType(Enum):
    """Layer content semantic classification type."""

    CONTENT = "content"
    BACKGROUND = "background"
    TEXTURE = "texture"
    TEXT = "text"
    SHAPE = "shape"
    IMAGE = "image"
    ADJUSTMENT = "adjustment"
    EFFECT = "effect"
    MASK = "mask"
    GROUP = "group"
    PIXEL = "pixel"
    VECTOR = "vector"
    SMART_OBJECT = "smart_object"
    UNKNOWN = "unknown"


# ── Z-Layer / Composition Order ──


class ZLayer(Enum):
    """Z-order layer position."""

    BOTTOM = -1
    MIDDLE = 0
    TOP = 1
    TOPMOST = 2


class CompositionOrder(Enum):
    """Order for compositing visual layers."""

    BACK_TO_FRONT = "back_to_front"
    FRONT_TO_BACK = "front_to_back"


# ── Camera Keyframe ──


@dataclass(frozen=True)
class CameraKeyframe:
    """A single camera keyframe."""

    frame: int
    center_x: float
    center_y: float
    zoom: float
    action_hint: str = "hold"


__all__ = [
    "CameraKeyframe",
    "CompositionOrder",
    "ContentType",
    "ToolType",
    "ZLayer",
]

"""Goal: Domain-level shared types — actor state, tool type, content type, z-layer, etc."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


# ── Actor State ──


class ActorState(Enum):
    """Virtual actor lifecycle states."""

    IDLE = "idle"
    BUSY = "busy"
    MOVING = "moving"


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
    """Layer content type."""

    BACKGROUND = "background"
    TEXTURE = "texture"
    TEXT = "text"
    SHAPE = "shape"
    IMAGE = "image"
    ADJUSTMENT = "adjustment"
    EFFECT = "effect"
    MASK = "mask"
    GROUP = "group"
    CONTENT = "content"
    UNKNOWN = "unknown"


# ── Z-Layer / Composition Order ──


class ZLayer(Enum):
    """Z-order layer position."""

    BOTTOM = -1
    MIDDLE = 0
    TOP = 1
    TOPMOST = 2


class CompositionOrder(Enum):
    """Order for compositing layers."""

    BACK_TO_FRONT = "back_to_front"
    FRONT_TO_BACK = "front_to_back"


# ── Narrative Mask Types ──


class NarrativeMaskType(Enum):
    """Types of reveal mask strategies."""

    PIXEL = "pixel"
    FULL_REVEAL = "pixel"
    VECTOR = "vector"
    GRAYSCALE_ALPHA = "grayscale_alpha"
    BRUSH_STROKE = "brush_stroke"
    GRADUAL_REVEAL = "brush_stroke"
    STENCIL = "stencil"
    DEPTH_ALPHA = "depth_alpha"


# ── Camera Keyframe ──


@dataclass(frozen=True)
class CameraKeyframe:
    """A single camera keyframe."""

    frame: int
    center_x: float
    center_y: float
    zoom: float
    action_hint: str = "hold"


# ── Playback State ──


class PlaybackState(Enum):
    """Animator playback lifecycle."""

    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"
    LOOPING = "looping"


# ── Brush Reveal Mask (immutable contract) ──


@dataclass(frozen=True)
class BrushRevealMask:
    """Immutable contract for brush-based reveal masks."""

    mask_type: str = "brush"
    opacity_value: float = 1.0
    enabled: bool = True

    @property
    def is_visible(self) -> bool:
        return self.enabled and self.opacity_value > 0


# ── Semantic Zoom Intent ──


@dataclass(frozen=True)
class SemanticZoomIntent:
    """Intent for semantic zoom — why the camera is zooming."""

    showcase_target: str
    detail_level: float = 0.5
    narrative_purpose: str = "focus"
    technical_priority: int = 1
    emotional_weight: float = 0.5
    audience_attention_required: float = 0.7
    zoom_level: float = 2.0
    min_zoom_level: float = 1.0
    max_zoom_level: float = 10.0


# ── Transition Effect ──


@dataclass(frozen=True)
class TransitionEffect:
    """Transition effect between animation states."""

    effect_type: str = "fade"
    duration: float = 0.5
    progress: float = 0.0
    is_active: bool = False


# ── Animator Snapshot ──


@dataclass(frozen=True)
class AnimatorSnapshot:
    """Serializable snapshot of animator state."""

    actor_position_x: float = 0.0
    actor_position_y: float = 0.0
    actor_state: str = "idle"
    tool_type: str = "default_cursor"
    current_frame: int = 0
    total_frames: int = 0
    cache_hits: int = 0
    cache_misses: int = 0


# ── Drag State ──


class DragState(Enum):
    """Drag cursor visual states."""

    IDLE = "idle"
    HOVER = "hover"
    GRABBING = "grabbing"
    DROPPING = "dropping"
    DISABLED = "disabled"


# ── Brush State ──


class BrushState(Enum):
    """Brush cursor lifecycle states."""

    IDLE = "idle"
    HOVER = "hover"
    PAINTING = "painting"
    LIFTING = "lifting"


__all__ = [
    "ActorState",
    "ToolType",
    "ContentType",
    "ZLayer",
    "CompositionOrder",
    "NarrativeMaskType",
    "CameraKeyframe",
    "PlaybackState",
    "BrushRevealMask",
    "SemanticZoomIntent",
    "TransitionEffect",
    "AnimatorSnapshot",
    "DragState",
    "BrushState",
]

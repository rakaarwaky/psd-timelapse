"""Goal: Animation frame and temporal value objects — frame numbers, counts, progress, duration, easing."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List


# ── Frame Rate ──


@dataclass(frozen=True)
class FrameRate:
    """Frames per second configuration."""

    fps: int = 30

    def __post_init__(self):
        if self.fps < 1:
            raise ValueError("FPS must be positive.")

    @property
    def frame_duration(self) -> float:
        return 1.0 / self.fps

    def frames_to_seconds(self, frames: int) -> float:
        return frames * self.frame_duration

    def seconds_to_frames(self, seconds: float) -> int:
        return int(seconds * self.fps)


# ── Duration ──


@dataclass(frozen=True)
class Duration:
    """Time duration in seconds."""

    seconds: float = 0.0

    def __post_init__(self):
        if self.seconds < 0:
            raise ValueError("Duration cannot be negative.")

    @property
    def milliseconds(self) -> float:
        return self.seconds * 1000

    @classmethod
    def from_frames(cls, frames: int, fps: int = 30) -> "Duration":
        return cls(frames / fps)

    @classmethod
    def from_minutes(cls, minutes: float) -> "Duration":
        return cls(minutes * 60)


# ── Frequency ──


@dataclass(frozen=True)
class Frequency:
    """Event frequency (events per second)."""

    hz: float = 1.0

    @property
    def period(self) -> float:
        return 1.0 / self.hz if self.hz > 0 else float("inf")


# ── Easing Types ──


class EasingType(Enum):
    """Easing function types for animation interpolation."""

    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    ELASTIC = "elastic"
    BOUNCE = "bounce"
    EXPONENTIAL = "exponential"


# ── Keyframe ──


@dataclass(frozen=True)
class Keyframe:
    """A single keyframe with value and easing."""

    frame: int
    value: float
    easing: EasingType = EasingType.LINEAR

    def __post_init__(self):
        if self.frame < 0:
            raise ValueError("Frame number cannot be negative.")


# ── Animation Curve ──


@dataclass(frozen=True)
class AnimationCurve:
    """Chain of keyframes defining an animation curve."""

    keyframes: List[Keyframe] = field(default_factory=list)

    @property
    def start_frame(self) -> int:
        return self.keyframes[0].frame if self.keyframes else 0

    @property
    def end_frame(self) -> int:
        return self.keyframes[-1].frame if self.keyframes else 0

    @property
    def total_frames(self) -> int:
        return self.end_frame - self.start_frame

    def add_keyframe(self, kf: Keyframe) -> "AnimationCurve":
        new_kfs = sorted(self.keyframes + [kf], key=lambda k: k.frame)
        return AnimationCurve(keyframes=new_kfs)


# ── Temporal State ──


@dataclass(frozen=True)
class TemporalState:
    """Snapshot of temporal progress in an animation."""

    current_frame: int = 0
    total_frames: int = 1
    is_paused: bool = False

    @property
    def progress(self) -> float:
        if self.total_frames == 0:
            return 1.0
        return min(1.0, self.current_frame / self.total_frames)

    @property
    def is_complete(self) -> bool:
        return self.current_frame >= self.total_frames

    def advance(self, frames: int = 1) -> "TemporalState":
        return TemporalState(
            current_frame=min(self.current_frame + frames, self.total_frames),
            total_frames=self.total_frames,
            is_paused=self.is_paused,
        )


# ── Frame Number ──


@dataclass(frozen=True)
class FrameNumber:
    """Absolute frame number in a timeline."""

    frame: int = 0

    def __post_init__(self):
        object.__setattr__(self, "frame", max(0, self.frame))

    def __add__(self, other: "FrameCount") -> "FrameNumber":
        return FrameNumber(frame=self.frame + other.count)

    def __sub__(self, other: "FrameNumber") -> "FrameCount":
        return FrameCount(count=max(0, self.frame - other.frame))

    def __lt__(self, other: "FrameNumber") -> bool:
        return self.frame < other.frame

    def __gt__(self, other: "FrameNumber") -> bool:
        return self.frame > other.frame


# ── Frame Count ──


@dataclass(frozen=True)
class FrameCount:
    """Number of frames (duration in frames)."""

    count: int = 0

    def __post_init__(self):
        object.__setattr__(self, "count", max(0, self.count))

    @property
    def is_zero(self) -> bool:
        return self.count == 0

    @classmethod
    def from_seconds(cls, seconds: float, fps: int = 30) -> "FrameCount":
        return cls(count=int(seconds * fps))

    def to_seconds(self, fps: int = 30) -> float:
        return self.count / fps if fps > 0 else 0.0

    def __add__(self, other: "FrameCount") -> "FrameCount":
        return FrameCount(count=self.count + other.count)


# ── Timeline Position ──


@dataclass(frozen=True)
class TimelinePosition:
    """Position on the animation timeline (combines frame number and time)."""

    frame: FrameNumber = field(default_factory=FrameNumber)
    time: Duration = field(default_factory=Duration)

    @classmethod
    def from_frame(cls, frame: int, fps: int = 30) -> "TimelinePosition":
        return cls(frame=FrameNumber(frame=frame), time=Duration(seconds=frame / fps))

    @property
    def is_at_start(self) -> bool:
        return self.frame.frame == 0


# ── Animation Progress ──


@dataclass(frozen=True)
class AnimationProgress:
    """Animation progress value (0.0 = start, 1.0 = complete)."""

    value: float = 0.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @property
    def is_complete(self) -> bool:
        return self.value >= 0.99

    @property
    def is_at_start(self) -> bool:
        return self.value < 0.01

    def remaining(self) -> float:
        return 1.0 - self.value

    def __str__(self) -> str:
        return f"{self.value:.1%}"


# ── Animation Enums ──


class ActionCategory(Enum):
    """Category of animation action."""

    REVEAL = "reveal"
    TRANSFORM = "transform"
    CAMERA = "camera"
    EFFECT = "effect"
    HOLD = "hold"


class ActionType(Enum):
    """Specific action types for animation."""

    BRUSH_STROKE = "brush_stroke"
    DRAG = "drag"
    FADE_IN = "fade_in"
    FADE_OUT = "fade_out"
    SCALE = "scale"
    ROTATE = "rotate"
    PAN = "pan"
    ZOOM = "zoom"
    HOLD = "hold"


class ActionHint(Enum):
    """Hints for action execution."""

    SMOOTH = "smooth"
    SNAP = "snap"
    ELASTIC = "elastic"
    BOUNCE = "bounce"


class BrushPathType(Enum):
    """Path types for brush strokes."""

    LINEAR = "linear"
    CURVED = "curved"
    SPIRAL = "spiral"
    RANDOM = "random"
    FOLLOW_CONTOUR = "follow_contour"


class PathDirection(Enum):
    """Semantic direction for auto-planning and movement."""

    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    UP_LEFT = "up_left"
    UP_RIGHT = "up_right"
    DOWN_LEFT = "down_left"
    DOWN_RIGHT = "down_right"
    CLOCKWISE = "clockwise"
    COUNTER_CLOCKWISE = "counter_clockwise"
    INWARD = "inward"
    OUTWARD = "outward"
    RANDOM = "random"
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    FOLLOW_PATH = "follow_path"

    @property
    def is_cardinal(self) -> bool:
        return self in (
            PathDirection.UP,
            PathDirection.DOWN,
            PathDirection.LEFT,
            PathDirection.RIGHT,
        )

    @property
    def is_diagonal(self) -> bool:
        return self in (
            PathDirection.UP_LEFT,
            PathDirection.UP_RIGHT,
            PathDirection.DOWN_LEFT,
            PathDirection.DOWN_RIGHT,
        )

    @property
    def is_circular(self) -> bool:
        return self in (PathDirection.CLOCKWISE, PathDirection.COUNTER_CLOCKWISE)

    @property
    def is_radial(self) -> bool:
        return self in (PathDirection.INWARD, PathDirection.OUTWARD)

    def get_opposite(self) -> "PathDirection":
        opposites = {
            PathDirection.UP: PathDirection.DOWN,
            PathDirection.DOWN: PathDirection.UP,
            PathDirection.LEFT: PathDirection.RIGHT,
            PathDirection.RIGHT: PathDirection.LEFT,
            PathDirection.UP_LEFT: PathDirection.DOWN_RIGHT,
            PathDirection.UP_RIGHT: PathDirection.DOWN_LEFT,
            PathDirection.DOWN_LEFT: PathDirection.UP_RIGHT,
            PathDirection.DOWN_RIGHT: PathDirection.UP_LEFT,
            PathDirection.CLOCKWISE: PathDirection.COUNTER_CLOCKWISE,
            PathDirection.COUNTER_CLOCKWISE: PathDirection.CLOCKWISE,
            PathDirection.INWARD: PathDirection.OUTWARD,
            PathDirection.OUTWARD: PathDirection.INWARD,
            PathDirection.RANDOM: PathDirection.RANDOM,
            PathDirection.FOLLOW_PATH: PathDirection.FOLLOW_PATH,
        }
        return opposites.get(self, self)

    def __str__(self) -> str:
        return f"PathDirection.{self.name}"


# ── Animation Configs ──


@dataclass(frozen=True)
class CacheConfig:
    """Default cache configuration for animation frames."""

    max_entries: int = 1000

    @property
    def is_unlimited(self) -> bool:
        return self.max_entries <= 0


@dataclass(frozen=True)
class PlaybackConfig:
    """Default playback configuration for animation timelines."""

    max_loops: int = 1
    auto_start: bool = False
    stop_on_complete: bool = True


@dataclass(frozen=True)
class JitterConfig:
    """Default jitter configuration for human-like variation."""

    enabled: bool = True
    intensity: float = 0.1
    seed: int = 42
    multiplier: int = 1000

    @property
    def is_disabled(self) -> bool:
        return not self.enabled or self.intensity <= 0.0


# ── Animation Actions ──


class RevealStyle(Enum):
    """How layers are revealed in animation."""

    BRUSH = "brush"
    DRAG = "drag"
    FADE = "fade"
    INSTANT = "instant"
    SCALE = "scale"


# ── Playback State ──


class PlaybackState(Enum):
    """Animator playback lifecycle."""

    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"
    LOOPING = "looping"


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


__all__ = [
    # Temporal
    "FrameRate",
    "Duration",
    "Frequency",
    "EasingType",
    "Keyframe",
    "AnimationCurve",
    "TemporalState",
    # Frames
    "FrameNumber",
    "FrameCount",
    "TimelinePosition",
    "AnimationProgress",
    # Enums
    "ActionCategory",
    "ActionType",
    "ActionHint",
    "BrushPathType",
    "PathDirection",
    "RevealStyle",
    "PlaybackState",
    "ActorState",
    "ToolType",
    # Configs
    "CacheConfig",
    "PlaybackConfig",
    "JitterConfig",
]

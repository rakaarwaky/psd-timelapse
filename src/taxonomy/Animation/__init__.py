"""Goal: Animation domain exports."""

from __future__ import annotations

# Temporal & Frames (Value Objects)
from .Animation_vo import (
    # Temporal
    FrameRate,
    Duration,
    Frequency,
    EasingType,
    Keyframe,
    AnimationCurve,
    TemporalState,
    # Frames
    FrameNumber,
    FrameCount,
    TimelinePosition,
    AnimationProgress,
    # Enums
    ActionCategory,
    ActionType,
    ActionHint,
    BrushPathType,
    PathDirection,
    RevealStyle,
)

# Entities
from .Animation_entity import (
    VirtualActor,
    PlaybackController,
    AnimationCache,
    JitterEngine,
)

# Events
from .Animation_event import (
    AnimationStartedEvent,
    BrushStrokeAnimatedEvent,
    DragAnimatedEvent,
    KeyframeInterpolatedEvent,
    AnimationCompletedEvent,
    AnimationFailedEvent,
)

# Errors
from .Animation_error import (
    AnimationErrorCategory,
    TimelineEmptyError,
    InvalidKeyframeError,
    AnimationLayerNotFoundError,
    BezierPathFailedError,
    BrushRevealFailedError,
)

__all__ = [
    # Value Objects
    "FrameRate",
    "Duration",
    "Frequency",
    "EasingType",
    "Keyframe",
    "AnimationCurve",
    "TemporalState",
    "FrameNumber",
    "FrameCount",
    "TimelinePosition",
    "AnimationProgress",
    "ActionCategory",
    "ActionType",
    "ActionHint",
    "BrushPathType",
    "PathDirection",
    "RevealStyle",
    # Entities
    "VirtualActor",
    "PlaybackController",
    "AnimationCache",
    "JitterEngine",
    # Events
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
    # Errors
    "AnimationErrorCategory",
    "TimelineEmptyError",
    "InvalidKeyframeError",
    "AnimationLayerNotFoundError",
    "BezierPathFailedError",
    "BrushRevealFailedError",
]

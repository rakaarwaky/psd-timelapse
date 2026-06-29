"""Goal: Rendering domain exports."""

from __future__ import annotations

from .Rendering_event import (
    EncodingStartedEvent,
    EncodingProgressEvent,
    EncodingCompletedEvent,
    EncodingFailedEvent,
)
from .Rendering_error import (
    RenderErrorCategory,
    EncodingFailedError,
    FFmpegNotFoundError,
    InvalidCodecError,
    OutputWriteFailedError,
    ResourceExhaustedError,
)
from .Progress_event import (
    PhaseChangedEvent,
    FrameCompletedEvent,
    ProgressUpdatedEvent,
    ETAUpdatedEvent,
)

__all__ = [
    # Events
    "EncodingStartedEvent",
    "EncodingProgressEvent",
    "EncodingCompletedEvent",
    "EncodingFailedEvent",
    # Progress events
    "PhaseChangedEvent",
    "FrameCompletedEvent",
    "ProgressUpdatedEvent",
    "ETAUpdatedEvent",
    # Errors
    "RenderErrorCategory",
    "EncodingFailedError",
    "FFmpegNotFoundError",
    "InvalidCodecError",
    "OutputWriteFailedError",
    "ResourceExhaustedError",
]

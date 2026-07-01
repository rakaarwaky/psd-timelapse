# PURPOSE: Base event types for domain event bus

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from .taxonomy_common_vo import (
    Uuid,
    Timestamp,
    FrameCount,
    FrameNumber,
    RevealStyle,
    EasingType,
)
from .taxonomy_base_vo import ContentType

try:
    from .taxonomy_base_vo import LayerId
except ImportError:

    @dataclass(frozen=True)
    class LayerId:
        value: str = ""


from .taxonomy_camera_vo import ZoomLevel
from .taxonomy_layer_vo import LayerCount


# ── Event Category ──


class EventCategory(Enum):
    """Top-level event categories."""

    LIFECYCLE = "lifecycle"
    PROGRESS = "progress"
    SCRIPTING = "scripting"
    ANIMATION = "animation"
    COMPOSITING = "compositing"
    CAMERA = "camera"
    TEMPERAMENT = "temperament"
    RENDERING = "rendering"
    DECISION = "decision"
    HEALTH = "health"


# ── Event Severity ──


class EventSeverity(Enum):
    """Event severity/priority levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# ── Event Source ──


class EventSource(Enum):
    """System component that emits events."""

    AGENT = "agent"
    SCRIPTING_CAPABILITY = "scripting"
    ANIMATOR_CAPABILITY = "animator"
    COMPOSITOR_CAPABILITY = "compositor"
    RENDERING_CAPABILITY = "rendering"
    CAMERA_ENTITY = "camera"
    TEMPERAMENT_ENGINE = "temperament"
    JOB_QUEUE = "job_queue"
    API_SURFACE = "api_surface"
    SYSTEM = "system"


# ── Lifecycle Event Names ──


class LifecycleEventName:
    """Lifecycle event name constants."""

    JOB_SUBMITTED = "lifecycle.job_submitted"
    JOB_STARTED = "lifecycle.job_started"
    JOB_COMPLETED = "lifecycle.job_completed"
    JOB_FAILED = "lifecycle.job_failed"
    JOB_CANCELLED = "lifecycle.job_cancelled"


# ── Progress Event Names ──


class ProgressEventName:
    """Progress event name constants."""

    PHASE_CHANGED = "progress.phase_changed"
    FRAME_COMPLETED = "progress.frame_completed"
    PROGRESS_UPDATED = "progress.updated"
    ETA_UPDATED = "progress.eta_updated"


# ── Scripting Event Names ──


class ScriptingEventName:
    """Scripting event name constants."""

    PSD_PARSED = "scripting.psd_parsed"
    LAYER_ANALYZED = "scripting.layer_analyzed"
    TIMELINE_GENERATED = "scripting.timeline_generated"
    SCRIPTING_FAILED = "scripting.failed"
    LAYER_CLASSIFIED = "scripting.layer_classified"


# ── Animation Event Names ──


class AnimationEventName:
    """Animation event name constants."""

    ANIMATION_STARTED = "animation.started"
    ANIMATION_COMPLETED = "animation.completed"
    BRUSH_STROKE_ANIMATED = "animation.brush_stroke"
    DRAG_ANIMATED = "animation.drag"
    KEYFRAME_INTERPOLATED = "animation.keyframe_interpolated"
    ANIMATION_FAILED = "animation.failed"


# ── Compositing Event Names ──


class CompositingEventName:
    """Compositing event name constants."""

    COMPOSITING_STARTED = "compositing.started"
    COMPOSITING_COMPLETED = "compositing.completed"
    FRAME_COMPOSITED = "compositing.frame_composited"
    BLEND_MODE_APPLIED = "compositing.blend_applied"
    CURSOR_OVERLAY_ADDED = "compositing.cursor_overlay"
    UI_OVERLAY_ADDED = "compositing.ui_overlay"
    COMPOSITING_FAILED = "compositing.failed"


# ── Camera Event Names ──


class CameraEventName:
    """Camera event name constants."""

    CAMERA_MOVED = "camera.moved"
    ZOOM_CHANGED = "camera.zoom_changed"
    VIEWPORT_UPDATED = "camera.viewport_updated"
    CAMERA_PATH_COMPUTED = "camera.path_computed"
    CAMERA_FAILED = "camera.failed"


# ── Temperament Event Names ──


class TemperamentEventName:
    """Temperament event name constants."""

    TEMPERAMENT_APPLIED = "temperament.applied"
    HESITATION_OCCURRED = "temperament.hesitation"
    VARIATION_ADDED = "temperament.variation"
    SPEED_CHANGED = "temperament.speed_changed"


# ── Rendering Event Names ──


class RenderingEventName:
    """Rendering event name constants."""

    ENCODING_STARTED = "rendering.encoding_started"
    ENCODING_PROGRESS = "rendering.encoding_progress"
    ENCODING_COMPLETED = "rendering.encoding_completed"
    ENCODING_FAILED = "rendering.encoding_failed"
    OUTPUT_GENERATED = "rendering.output_generated"


# ── Decision Event Names ──


class DecisionEventName:
    """Decision event name constants."""

    LAYER_CLASSIFIED = "decision.layer_classified"
    NARRATIVE_PLANNED = "decision.narrative_planned"
    TIMELINE_ORDERED = "decision.timeline_ordered"
    DECISION_OVERRIDDEN = "decision.overridden"


# ── Health Event Names ──


class HealthEventName:
    """Health event name constants."""

    WARNING_RAISED = "health.warning"
    ERROR_OCCURRED = "health.error"
    SYSTEM_RECOVERED = "health.recovered"
    MEMORY_HIGH = "health.memory_high"
    DISK_SPACE_LOW = "health.disk_low"


# ── Base Event ──


@dataclass(frozen=True)
class BaseDomainEvent:
    """Minimal base domain event marker."""

    event_type: str = ""


# ── Event Payload ──


@dataclass(frozen=True)
class EventPayload:
    """Standard envelope format for domain events. Carries immutable event data with correlation metadata."""

    event_id: Uuid
    event_type: str
    category: EventCategory
    source: EventSource
    severity: EventSeverity
    timestamp: Timestamp
    data: Dict[str, Any]
    correlation_id: Optional[Uuid] = None
    job_id: Optional[str] = None

    @staticmethod
    def create(
        event_type: str,
        category: EventCategory,
        source: EventSource,
        data: Dict[str, Any],
        severity: EventSeverity = EventSeverity.INFO,
        correlation_id: Optional[Uuid] = None,
        job_id: Optional[str] = None,
    ) -> "EventPayload":
        return EventPayload(
            event_id=Uuid(),
            event_type=event_type,
            category=category,
            source=source,
            severity=severity,
            timestamp=Timestamp.now(),
            data=data,
            correlation_id=correlation_id,
            job_id=job_id,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": str(self.event_id),
            "event_type": self.event_type,
            "category": self.category.value,
            "source": self.source.value,
            "severity": self.severity.value,
            "timestamp": self.timestamp.value.isoformat(),
            "data": self.data,
            "correlation_id": str(self.correlation_id) if self.correlation_id else None,
            "job_id": self.job_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EventPayload":
        return cls(
            event_id=Uuid(data["event_id"]),
            event_type=data["event_type"],
            category=EventCategory(data["category"]),
            source=EventSource(data["source"]),
            severity=EventSeverity(data["severity"]),
            timestamp=Timestamp(datetime.fromisoformat(data["timestamp"])),
            data=data.get("data", {}),
            correlation_id=Uuid(data["correlation_id"])
            if data.get("correlation_id")
            else None,
            job_id=data.get("job_id"),
        )


# ── Event-Specific Value Objects (re-export from existing types) ──

EventRevealStyle = RevealStyle
EventEasingType = EasingType
EventContentType = ContentType
EventZoomLevel = ZoomLevel
EventLayerCount = LayerCount
EventFrameNumber = FrameNumber
EventFrameCount = FrameCount


# ── Additional Event Value Objects (unique to events) ──


@dataclass(frozen=True)
class JobId:
    """Unique identifier for a processing job."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Job ID cannot be empty")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class Filename:
    """PSD filename value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Filename cannot be empty")

    @property
    def extension(self) -> str:
        return self.value.rsplit(".", 1)[-1] if "." in self.value else ""

    @property
    def is_psd(self) -> bool:
        return self.extension.lower() == "psd"


@dataclass(frozen=True)
class PhaseName:
    """Pipeline phase name value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Phase name cannot be empty")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class ErrorCode:
    """Error code value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Error code cannot be empty")


@dataclass(frozen=True)
class ErrorMessage:
    """Error message value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Error message cannot be empty")


@dataclass(frozen=True)
class OutputPath:
    """Output file path value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Output path cannot be empty")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class TimelineId:
    """Timeline identifier value object."""

    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("Timeline ID cannot be empty")


@dataclass(frozen=True)
class DurationMs:
    """Duration in milliseconds value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))

    @property
    def seconds(self) -> float:
        return self.value / 1000.0

    def __str__(self) -> str:
        return f"{self.value:.0f}ms"


@dataclass(frozen=True)
class DurationSeconds:
    """Duration in seconds value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))

    @property
    def milliseconds(self) -> float:
        return self.value * 1000.0

    def __str__(self) -> str:
        return f"{self.value:.1f}s"


@dataclass(frozen=True)
class FileSize:
    """File size in bytes value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))

    @property
    def megabytes(self) -> float:
        return self.value / (1024 * 1024)

    @property
    def gigabytes(self) -> float:
        return self.value / (1024 * 1024 * 1024)


@dataclass(frozen=True)
class ActionCount:
    """Number of actions value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class BlendCount:
    """Number of blend operations value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class ProgressPercent:
    """Progress percentage value object (0-100)."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(100.0, self.value)))

    @property
    def ratio(self) -> float:
        return self.value / 100.0

    @property
    def is_complete(self) -> bool:
        return self.value >= 99.9


@dataclass(frozen=True)
class EtaSeconds:
    """Estimated time remaining value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))

    @property
    def minutes(self) -> float:
        return self.value / 60.0


@dataclass(frozen=True)
class Fps:
    """Frames per second value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.1, self.value))


@dataclass(frozen=True)
class RemainingFrames:
    """Remaining frames to process value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class FrameIndex:
    """Frame index in sequence value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class PathType:
    """Camera path type name value object."""

    value: str


@dataclass(frozen=True)
class NarrativeStyle:
    """Narrative style name value object."""

    value: str


@dataclass(frozen=True)
class TemperamentName:
    """Temperament name value object."""

    value: str


@dataclass(frozen=True)
class Codec:
    """Video codec name value object."""

    value: str


@dataclass(frozen=True)
class QualityPresetName:
    """Quality preset name value object."""

    value: str


@dataclass(frozen=True)
class Reason:
    """Reason/cancellation reason value object."""

    value: str


@dataclass(frozen=True)
class RecoveryAction:
    """Recovery action description value object."""

    value: str


@dataclass(frozen=True)
class ComponentName:
    """System component name value object."""

    value: str


@dataclass(frozen=True)
class WarningMessage:
    """Warning message value object."""

    value: str


@dataclass(frozen=True)
class StackTrace:
    """Stack trace value object."""

    value: str


@dataclass(frozen=True)
class FFmpegStderr:
    """FFmpeg stderr output value object."""

    value: str


@dataclass(frozen=True)
class Coordinate2D:
    """2D coordinate value object."""

    x: float
    y: float


@dataclass(frozen=True)
class Dimensions2D:
    """2D dimensions value object."""

    width: int
    height: int


@dataclass(frozen=True)
class LayerNameValue:
    """Layer name string value object."""

    value: str


@dataclass(frozen=True)
class ReasonValue:
    """Reason string value object."""

    value: str


@dataclass(frozen=True)
class MemoryMB:
    """Memory in megabytes value object."""

    value: float


@dataclass(frozen=True)
class DiskGB:
    """Disk space in gigabytes value object."""

    value: float


@dataclass(frozen=True)
class FilePathValue:
    """File path string value object."""

    value: str


@dataclass(frozen=True)
class ConfidenceScore:
    """Confidence score value object (0-1)."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))


@dataclass(frozen=True)
class DecisionType:
    """Decision type name value object."""

    value: str


@dataclass(frozen=True)
class ActCount:
    """Number of narrative acts value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class DecisionCount:
    """Number of narrative decisions value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class StrokeCount:
    """Number of brush strokes value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class KeyframeCount:
    """Number of keyframes value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class ReasoningText:
    """Reasoning explanation text value object."""

    value: str


@dataclass(frozen=True)
class SpeedValue:
    """Speed multiplier value object."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, self.value))


@dataclass(frozen=True)
class IntensityValue:
    """Intensity value object (0-1)."""

    value: float

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))


@dataclass(frozen=True)
class FrameDuration:
    """Duration in frames value object."""

    value: int

    def __post_init__(self):
        object.__setattr__(self, "value", max(0, self.value))


@dataclass(frozen=True)
class ReasonText:
    """Reason explanation text value object."""

    value: str


@dataclass(frozen=True)
class OriginalValue:
    """Original value before change value object."""

    value: str


@dataclass(frozen=True)
class OverriddenValue:
    """New value after override value object."""

    value: str


@dataclass(frozen=True)
class ErrorCategory:
    """Error category value object."""

    value: str


@dataclass(frozen=True)
class ErrorContext:
    """Error context value object."""

    data: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BlendModeName:
    """Blend mode name value object."""

    value: str


@dataclass(frozen=True)
class CursorStyleName:
    """Cursor style name value object."""

    value: str


__all__ = [
    "EventCategory",
    "EventSeverity",
    "EventSource",
    "LifecycleEventName",
    "ProgressEventName",
    "ScriptingEventName",
    "AnimationEventName",
    "CompositingEventName",
    "CameraEventName",
    "TemperamentEventName",
    "RenderingEventName",
    "DecisionEventName",
    "HealthEventName",
    "EventPayload",
    "EventRevealStyle",
    "EventEasingType",
    "EventContentType",
    "EventZoomLevel",
    "EventLayerCount",
    "EventFrameNumber",
    "EventFrameCount",
    "JobId",
    "Filename",
    "PhaseName",
    "ErrorCode",
    "ErrorMessage",
    "OutputPath",
    "TimelineId",
    "DurationMs",
    "DurationSeconds",
    "FileSize",
    "ActionCount",
    "BlendCount",
    "ProgressPercent",
    "EtaSeconds",
    "Fps",
    "RemainingFrames",
    "FrameIndex",
    "PathType",
    "NarrativeStyle",
    "TemperamentName",
    "Codec",
    "QualityPresetName",
    "Reason",
    "RecoveryAction",
    "ComponentName",
    "WarningMessage",
    "StackTrace",
    "FFmpegStderr",
    "Coordinate2D",
    "Dimensions2D",
    "LayerNameValue",
    "ReasonValue",
    "MemoryMB",
    "DiskGB",
    "FilePathValue",
    "ConfidenceScore",
    "DecisionType",
    "ActCount",
    "DecisionCount",
    "StrokeCount",
    "KeyframeCount",
    "ReasoningText",
    "SpeedValue",
    "IntensityValue",
    "FrameDuration",
    "ReasonText",
    "OriginalValue",
    "OverriddenValue",
    "ErrorCategory",
    "ErrorContext",
    "BlendModeName",
    "CursorStyleName",
]

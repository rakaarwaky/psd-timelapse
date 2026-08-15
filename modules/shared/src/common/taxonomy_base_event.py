# PURPOSE: Base event types for domain event bus

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID
from enum import Enum, StrEnum
from typing import Dict, Optional

from .taxonomy_common_vo import (
    Uuid,
    Timestamp,
    FrameCount,
    FrameNumber,
    RevealStyle,
    EasingType,
    ZoomLevel,
    LayerCount,
)
from .taxonomy_base_vo import ContentType
from .taxonomy_event_constant import (
    LIFECYCLEEVENTNAME_JOB_SUBMITTED,
    LIFECYCLEEVENTNAME_JOB_STARTED,
    LIFECYCLEEVENTNAME_JOB_COMPLETED,
    LIFECYCLEEVENTNAME_JOB_FAILED,
    LIFECYCLEEVENTNAME_JOB_CANCELLED,
    PROGRESSEVENTNAME_PHASE_CHANGED,
    PROGRESSEVENTNAME_FRAME_COMPLETED,
    PROGRESSEVENTNAME_PROGRESS_UPDATED,
    PROGRESSEVENTNAME_ETA_UPDATED,
    SCRIPTINGEVENTNAME_PSD_PARSED,
    SCRIPTINGEVENTNAME_LAYER_ANALYZED,
    SCRIPTINGEVENTNAME_TIMELINE_GENERATED,
    SCRIPTINGEVENTNAME_SCRIPTING_FAILED,
    SCRIPTINGEVENTNAME_LAYER_CLASSIFIED,
    ANIMATIONEVENTNAME_ANIMATION_STARTED,
    ANIMATIONEVENTNAME_ANIMATION_COMPLETED,
    ANIMATIONEVENTNAME_BRUSH_STROKE_ANIMATED,
    ANIMATIONEVENTNAME_DRAG_ANIMATED,
    ANIMATIONEVENTNAME_KEYFRAME_INTERPOLATED,
    ANIMATIONEVENTNAME_ANIMATION_FAILED,
    COMPOSITINGEVENTNAME_COMPOSITING_STARTED,
    COMPOSITINGEVENTNAME_COMPOSITING_COMPLETED,
    COMPOSITINGEVENTNAME_FRAME_COMPOSITED,
    COMPOSITINGEVENTNAME_BLEND_MODE_APPLIED,
    COMPOSITINGEVENTNAME_CURSOR_OVERLAY_ADDED,
    COMPOSITINGEVENTNAME_UI_OVERLAY_ADDED,
    COMPOSITINGEVENTNAME_COMPOSITING_FAILED,
    CAMERAEVENTNAME_CAMERA_MOVED,
    CAMERAEVENTNAME_ZOOM_CHANGED,
    CAMERAEVENTNAME_VIEWPORT_UPDATED,
    CAMERAEVENTNAME_CAMERA_PATH_COMPUTED,
    CAMERAEVENTNAME_CAMERA_FAILED,
    TEMPERAMENTEVENTNAME_TEMPERAMENT_APPLIED,
    TEMPERAMENTEVENTNAME_HESITATION_OCCURRED,
    TEMPERAMENTEVENTNAME_VARIATION_ADDED,
    TEMPERAMENTEVENTNAME_SPEED_CHANGED,
    RENDERINGEVENTNAME_ENCODING_STARTED,
    RENDERINGEVENTNAME_ENCODING_PROGRESS,
    RENDERINGEVENTNAME_ENCODING_COMPLETED,
    RENDERINGEVENTNAME_ENCODING_FAILED,
    RENDERINGEVENTNAME_OUTPUT_GENERATED,
    DECISIONEVENTNAME_LAYER_CLASSIFIED,
    DECISIONEVENTNAME_NARRATIVE_PLANNED,
    DECISIONEVENTNAME_TIMELINE_ORDERED,
    DECISIONEVENTNAME_DECISION_OVERRIDDEN,
    HEALTHEVENTNAME_WARNING_RAISED,
    HEALTHEVENTNAME_ERROR_OCCURRED,
    HEALTHEVENTNAME_SYSTEM_RECOVERED,
    HEALTHEVENTNAME_MEMORY_HIGH,
    HEALTHEVENTNAME_DISK_SPACE_LOW,
)


# ── Event payload type aliases (decouple method scopes from raw primitives) ──

EventTypeName = str
EventData = Dict[str, object]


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


# ── Event Name Constants (values delegated to taxonomy_event_constant) ──


class LifecycleEventName(StrEnum):
    """Lifecycle event name constants."""

    JOB_SUBMITTED = LIFECYCLEEVENTNAME_JOB_SUBMITTED
    JOB_STARTED = LIFECYCLEEVENTNAME_JOB_STARTED
    JOB_COMPLETED = LIFECYCLEEVENTNAME_JOB_COMPLETED
    JOB_FAILED = LIFECYCLEEVENTNAME_JOB_FAILED
    JOB_CANCELLED = LIFECYCLEEVENTNAME_JOB_CANCELLED


class ProgressEventName(StrEnum):
    """Progress event name constants."""

    PHASE_CHANGED = PROGRESSEVENTNAME_PHASE_CHANGED
    FRAME_COMPLETED = PROGRESSEVENTNAME_FRAME_COMPLETED
    PROGRESS_UPDATED = PROGRESSEVENTNAME_PROGRESS_UPDATED
    ETA_UPDATED = PROGRESSEVENTNAME_ETA_UPDATED


class ScriptingEventName(StrEnum):
    """Scripting event name constants."""

    PSD_PARSED = SCRIPTINGEVENTNAME_PSD_PARSED
    LAYER_ANALYZED = SCRIPTINGEVENTNAME_LAYER_ANALYZED
    TIMELINE_GENERATED = SCRIPTINGEVENTNAME_TIMELINE_GENERATED
    SCRIPTING_FAILED = SCRIPTINGEVENTNAME_SCRIPTING_FAILED
    LAYER_CLASSIFIED = SCRIPTINGEVENTNAME_LAYER_CLASSIFIED


class AnimationEventName(StrEnum):
    """Animation event name constants."""

    ANIMATION_STARTED = ANIMATIONEVENTNAME_ANIMATION_STARTED
    ANIMATION_COMPLETED = ANIMATIONEVENTNAME_ANIMATION_COMPLETED
    BRUSH_STROKE_ANIMATED = ANIMATIONEVENTNAME_BRUSH_STROKE_ANIMATED
    DRAG_ANIMATED = ANIMATIONEVENTNAME_DRAG_ANIMATED
    KEYFRAME_INTERPOLATED = ANIMATIONEVENTNAME_KEYFRAME_INTERPOLATED
    ANIMATION_FAILED = ANIMATIONEVENTNAME_ANIMATION_FAILED


class CompositingEventName(StrEnum):
    """Compositing event name constants."""

    COMPOSITING_STARTED = COMPOSITINGEVENTNAME_COMPOSITING_STARTED
    COMPOSITING_COMPLETED = COMPOSITINGEVENTNAME_COMPOSITING_COMPLETED
    FRAME_COMPOSITED = COMPOSITINGEVENTNAME_FRAME_COMPOSITED
    BLEND_MODE_APPLIED = COMPOSITINGEVENTNAME_BLEND_MODE_APPLIED
    CURSOR_OVERLAY_ADDED = COMPOSITINGEVENTNAME_CURSOR_OVERLAY_ADDED
    UI_OVERLAY_ADDED = COMPOSITINGEVENTNAME_UI_OVERLAY_ADDED
    COMPOSITING_FAILED = COMPOSITINGEVENTNAME_COMPOSITING_FAILED


class CameraEventName(StrEnum):
    """Camera event name constants."""

    CAMERA_MOVED = CAMERAEVENTNAME_CAMERA_MOVED
    ZOOM_CHANGED = CAMERAEVENTNAME_ZOOM_CHANGED
    VIEWPORT_UPDATED = CAMERAEVENTNAME_VIEWPORT_UPDATED
    CAMERA_PATH_COMPUTED = CAMERAEVENTNAME_CAMERA_PATH_COMPUTED
    CAMERA_FAILED = CAMERAEVENTNAME_CAMERA_FAILED


class TemperamentEventName(StrEnum):
    """Temperament event name constants."""

    TEMPERAMENT_APPLIED = TEMPERAMENTEVENTNAME_TEMPERAMENT_APPLIED
    HESITATION_OCCURRED = TEMPERAMENTEVENTNAME_HESITATION_OCCURRED
    VARIATION_ADDED = TEMPERAMENTEVENTNAME_VARIATION_ADDED
    SPEED_CHANGED = TEMPERAMENTEVENTNAME_SPEED_CHANGED


class RenderingEventName(StrEnum):
    """Rendering event name constants."""

    ENCODING_STARTED = RENDERINGEVENTNAME_ENCODING_STARTED
    ENCODING_PROGRESS = RENDERINGEVENTNAME_ENCODING_PROGRESS
    ENCODING_COMPLETED = RENDERINGEVENTNAME_ENCODING_COMPLETED
    ENCODING_FAILED = RENDERINGEVENTNAME_ENCODING_FAILED
    OUTPUT_GENERATED = RENDERINGEVENTNAME_OUTPUT_GENERATED


class DecisionEventName(StrEnum):
    """Decision event name constants."""

    LAYER_CLASSIFIED = DECISIONEVENTNAME_LAYER_CLASSIFIED
    NARRATIVE_PLANNED = DECISIONEVENTNAME_NARRATIVE_PLANNED
    TIMELINE_ORDERED = DECISIONEVENTNAME_TIMELINE_ORDERED
    DECISION_OVERRIDDEN = DECISIONEVENTNAME_DECISION_OVERRIDDEN


class HealthEventName(StrEnum):
    """Health event name constants."""

    WARNING_RAISED = HEALTHEVENTNAME_WARNING_RAISED
    ERROR_OCCURRED = HEALTHEVENTNAME_ERROR_OCCURRED
    SYSTEM_RECOVERED = HEALTHEVENTNAME_SYSTEM_RECOVERED
    MEMORY_HIGH = HEALTHEVENTNAME_MEMORY_HIGH
    DISK_SPACE_LOW = HEALTHEVENTNAME_DISK_SPACE_LOW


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
    event_type: EventTypeName
    category: EventCategory
    source: EventSource
    severity: EventSeverity
    timestamp: Timestamp
    data: EventData
    correlation_id: Optional[Uuid] = None
    job_id: Optional[str] = None

    @staticmethod
    def create(
        event_type: EventTypeName,
        category: EventCategory,
        source: EventSource,
        data: EventData,
        severity: EventSeverity = EventSeverity.INFO,
        correlation_id=None,
        job_id=None,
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

    def to_dict(self) -> EventData:
        return {
            "event_id": f"{self.event_id}",
            "event_type": self.event_type,
            "category": self.category.value,
            "source": self.source.value,
            "severity": self.severity.value,
            "timestamp": datetime.fromtimestamp(
                self.timestamp.epoch_seconds, tz=timezone.utc
            ).isoformat(),
            "data": self.data,
            "correlation_id": f"{self.correlation_id}" if self.correlation_id else None,
            "job_id": self.job_id,
        }

    @classmethod
    def from_dict(cls, data: EventData) -> "EventPayload":
        raw_timestamp = data.get("timestamp")
        raw_payload = data.get("data", {})
        if not isinstance(raw_timestamp, str):
            raise TypeError("Event timestamp must be an ISO-8601 string")
        if not isinstance(raw_payload, dict):
            raise TypeError("Event data must be a mapping")

        raw_event_id = data.get("event_id")
        if not isinstance(raw_event_id, str):
            raise TypeError("Event id must be a UUID string")
        raw_correlation_id = data.get("correlation_id")
        if raw_correlation_id is not None and not isinstance(raw_correlation_id, str):
            raise TypeError("Correlation id must be a UUID string or null")
        raw_event_type = data.get("event_type")
        raw_job_id = data.get("job_id")
        if not isinstance(raw_event_type, str):
            raise TypeError("Event type must be a string")
        if raw_job_id is not None and not isinstance(raw_job_id, str):
            raise TypeError("Job id must be a string or null")

        timestamp = datetime.fromisoformat(raw_timestamp).timestamp()
        return cls(
            event_id=Uuid(UUID(raw_event_id)),
            event_type=raw_event_type,
            category=EventCategory(data["category"]),
            source=EventSource(data["source"]),
            severity=EventSeverity(data["severity"]),
            timestamp=Timestamp(timestamp),
            data=raw_payload,
            correlation_id=Uuid(UUID(raw_correlation_id))
            if raw_correlation_id is not None
            else None,
            job_id=raw_job_id,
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
class ResourceType:
    """System resource type value object."""

    value: str


@dataclass(frozen=True)
class QueueSize:
    """Queue size value object."""

    value: int


@dataclass(frozen=True)
class JobState:
    """Job state value object."""

    value: str


@dataclass(frozen=True)
class QualityPresetName(StrEnum):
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

    data: EventData = field(default_factory=dict)


@dataclass(frozen=True)
class BlendModeName(StrEnum):
    """Blend mode name value object."""

    value: str


@dataclass(frozen=True)
class CursorStyleName(StrEnum):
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

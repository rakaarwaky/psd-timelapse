from collections.abc import Mapping
"""Cross-module common primitive value objects."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum, StrEnum
from enum import Enum
from uuid import UUID, uuid4

# ── Primitives ──


@dataclass(frozen=True)
class Uuid:
    """Universally unique identifier value object."""

    value: UUID = field(default_factory=uuid4)

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class Timestamp:
    epoch_seconds: float = 0.0
class FilePath:
    """Filesystem path value object."""

    @property
    def value(self) -> datetime:
        """Return the timestamp as an aware UTC datetime."""
        return datetime.fromtimestamp(self.epoch_seconds, tz=UTC)
    value: str = ""

    @classmethod
    def now(cls) -> Timestamp:
        import time

        return cls(epoch_seconds=time.time())
@dataclass(frozen=True)
class Duration:
    """Time duration in seconds."""

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> Timestamp:
        """Build a timestamp from the serialized timestamp mapping."""
        raw_timestamp = data.get("timestamp", 0.0)
        if isinstance(raw_timestamp, (int, float)):
            return cls(epoch_seconds=float(raw_timestamp))
        if isinstance(raw_timestamp, str):
            return cls(epoch_seconds=datetime.fromisoformat(raw_timestamp).timestamp())
        raise TypeError("timestamp must be an epoch number or ISO-8601 string")
    seconds: float = 0.0


@dataclass(frozen=True)
class LayerId:
    value: str = ""
class FrameCount:
    """Number of total frames."""

    value: int = 0


@dataclass(frozen=True)
class FilePath:
    value: str = ""
class FrameRate:
    """Frames per second configuration."""

    fps: float = 30.0


@dataclass(frozen=True)
class ByteSize:
    bytes: int = 0
class Rect2D:
    """Two-dimensional rectangle geometry."""

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

class IdentityStatus(Enum):
    PENDING = "pending"
    RESOLVED = "resolved"
    FAILED = "failed"


@dataclass(frozen=True)
class ResultBox:
    ok: bool = True
    value: object = None
    error: str | None = None
class Bounds:
    """Spatial bounds of a layer or region within the canvas."""

    @classmethod
    def success(cls, value: object = None) -> ResultBox:
        return cls(ok=True, value=value)
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    angle_degrees: float = 0.0

    @classmethod
    def failure(cls, error: str) -> ResultBox:
        return cls(ok=False, error=error)
    @property
    def area(self) -> float:
        return float(self.width * self.height)


# ── Visual ──
class BlendMode(Enum):
    """Photoshop layer blend modes."""


class BlendMode(Enum):
    NORMAL = "normal"
    DISSOLVE = "dissolve"
    DARKEN = "darken"
    MULTIPLY = "multiply"
    COLOR_BURN = "color_burn"
    LINEAR_BURN = "linear_burn"
    LIGHTEN = "lighten"
    SCREEN = "screen"
    COLOR_DODGE = "color_dodge"
    LINEAR_DODGE = "linear_dodge"
    OVERLAY = "overlay"
    SOFT_LIGHT = "soft_light"
    HARD_LIGHT = "hard_light"
    VIVID_LIGHT = "vivid_light"
    DIFFERENCE = "difference"
    EXCLUSION = "exclusion"
    HUE = "hue"
    SATURATION = "saturation"
    COLOR = "color"
    LUMINOSITY = "luminosity"


@dataclass(frozen=True)
class Opacity:
    """Visual opacity scalar between 0.0 and 1.0."""

    value: float = 1.0

    @classmethod
    def full(cls) -> Opacity:
        return cls(value=1.0)


@dataclass(frozen=True)
class ColorTuple:
    r: int = 0
    g: int = 0
    b: int = 0
    a: int = 255

    def to_tuple(self) -> tuple[int, int, int, int]:
        return (self.r, self.g, self.b, self.a)


class ColorMode(Enum):
    RGB = "RGB"
    RGBA = "RGBA"
    Grayscale = "Grayscale"
    CMYK = "CMYK"


# ── Geometry ──


@dataclass(frozen=True)
class Vector2:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class Size:
    width: int = 0
    height: int = 0


@dataclass(frozen=True)
class Rect2D:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0


@dataclass(frozen=True)
class Angle:
    degrees: float = 0.0


@dataclass(frozen=True)
class Transform2D:
    translate_x: float = 0.0
    translate_y: float = 0.0
    scale_x: float = 1.0
    scale_y: float = 1.0
    rotation: float = 0.0


# ── Spatial ──


@dataclass(frozen=True)
class WorldCoordinate:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class ViewportCoordinate:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class CursorConfig:
    """Default cursor configuration."""

    default_size: float = 16.0
    default_is_visible: bool = True
    default_is_active: bool = False


@dataclass(frozen=True)
class Resolution:
    width: int = 1920
    height: int = 1080


@dataclass(frozen=True)
class DotsPerInch:
    value: float = 72.0

    @classmethod
    def default_screen(cls) -> DotsPerInch:
        return cls(value=72.0)


@dataclass(frozen=True)
class ViewportDimensions:
    width: int = 1920
    height: int = 1080


@dataclass(frozen=True)
class PixelDimension:
    width: int = 0
    height: int = 0

    @classmethod
    def zero(cls) -> PixelDimension:
        return cls(width=0, height=0)


@dataclass(frozen=True)
class Distance:
    value: float = 0.0


# ── Temporal ──


@dataclass(frozen=True)
class FrameNumber:
    value: int = 0


@dataclass(frozen=True)
class FrameCount:
    value: int = 0


@dataclass(frozen=True)
class Duration:
    seconds: float = 0.0


@dataclass(frozen=True)
class FrameRate:
    fps: float = 30.0


class EasingType(Enum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    BOUNCE = "bounce"
    ELASTIC = "elastic"


@dataclass(frozen=True)
class EasingCurve:
    easing_type: EasingType = EasingType.LINEAR
    control_points: tuple = ()


class RevealStyle(Enum):
    FADE = "fade"
    WIPE = "wipe"
    BRUSH = "brush"
    ZOOM = "zoom"


class SequencingStrategy(StrEnum):
    """Select how a legacy compositor utility schedules its actions."""

    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    STAGGERED = "staggered"


# ── Animation ──


@dataclass(frozen=True)
class AnimationProgress:
    value: float = 0.0


@dataclass(frozen=True)
class AnimationPath:
    points: tuple = ()


@dataclass(frozen=True)
class AnimationConfig:
    """Configuration for animation operations."""
    duration: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))
    easing: str = "linear"


@dataclass(frozen=True)
class AnimationAction:
    """Action to be performed during animation."""
    action_type: str = "hold"
    target_id: str = ""


@dataclass(frozen=True)
class LayerState:
    """Current state of a layer."""
    layer_id: str = ""
    visible: bool = True
    opacity: ScalarVO = field(default_factory=lambda: ScalarVO(1.0))


@dataclass(frozen=True)
class SystemHealthVO:
    """System health metrics."""
    cpu_percent: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))
    memory_percent: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))
    disk_percent: ScalarVO = field(default_factory=lambda: ScalarVO(0.0))


# ── Layer ──


@dataclass(frozen=True, init=False)
class LayerCount:
    value: int = 0

    def __init__(self, value: int = 0, count: int | None = None) -> None:
        object.__setattr__(self, "value", value if count is None else count)

    @property
    def count(self) -> int:
        return self.value


@dataclass(frozen=True)
class ZoomLevel:
    multiplier: float = 1.0


@dataclass(frozen=True)
class LayerKind:
    PIXEL = "pixel"
    TEXT = "text"
    SHAPE = "shape"
    ADJUSTMENT = "adjustment"
    GROUP = "group"


# ── PSD ──


@dataclass(frozen=True)
class AssetType:
    PSD = "psd"
    IMAGE = "image"
    VIDEO = "video"


@dataclass(frozen=True)
class RenderableRequirements:
    min_width: int = 1920
    min_height: int = 1080
    codec: str = "h264"


@dataclass(frozen=True)
class CameraType:
    STATIC = "static"
    PAN = "pan"
    ZOOM = "zoom"


class TimelineCapability(Enum):
    LINEAR = "linear"
    EASED = "eased"


# ── Content ──


@dataclass(frozen=True)
class RenderLoopConfig:
    """Configuration for deterministic render loop bounds."""

    max_frames: int = 0
    loop_mode: str = "linear"


# ── Reporting ──


@dataclass(frozen=True)
class ValidationIssue:
    code: str = ""
    message: str = ""
    severity: str = "error"


@dataclass(frozen=True)
class PsdValidationResult:
    is_valid: bool = True
    issues: tuple = ()
    compliance_level: object = None
    details: dict = field(default_factory=dict)


# ── Persistent Identity ──


@dataclass
class PersistentIdentity:
    id: UUID = field(default_factory=uuid4)
    status: IdentityStatus = IdentityStatus.PENDING


# ── Config ──


class EngineState(Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


@dataclass(frozen=True)
class EngineProgress:
    current_frame: int = 0
    total_frames: int = 0
    percent: float = 0.0


class QualityPreset(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    ULTRA = "ultra"


# ── Animation-specific types (used by animator entities) ──


@dataclass(frozen=True)
class BrushConfig:
    reveal_mask_dynamic: bool = True
    reveal_mask_linked_to_actor: bool = False


class BrushState(Enum):
    IDLE = "idle"
    HOVER = "hover"
    PAINTING = "painting"
    LIFTING = "lifting"


class DragState(Enum):
    IDLE = "idle"
    HOVER = "hover"
    GRABBING = "grabbing"
    DROPPING = "dropped"


class NarrativeMaskType(Enum):
    GRAYSCALE_ALPHA = "grayscale_alpha"
    BINARY = "binary"
    SOFT = "soft"


@dataclass(frozen=True)
class Keyframe:
    """A single keyframe with value and easing."""

    frame: int = 0
    value: float = 0.0
    easing: EasingType = EasingType.LINEAR

    def __post_init__(self):
        if self.frame < 0:
            raise ValueError("Frame number cannot be negative.")


@dataclass(frozen=True)
class StaticHUD:
    elements: list = field(default_factory=list)
    visible: bool = True


@dataclass(frozen=True)
class HUDComponent:
    overlay: object = None
    static_hud: object = None
    frame_index: int = 0
    progress_percent: float = 0.0





@dataclass(frozen=True)
class ContextStaticHUD:
    enabled: bool = False


# ── Adapter Protocol Handle Value Objects ──
#
# Low-level adapter protocols (image libraries, arrays, video writers, etc.) move
# opaque buffers and handles between infrastructure implementations. These are
# represented as value objects so contracts never leak raw primitives into
# method signatures.


@dataclass(frozen=True)
class ImageBufferVO:
    """Opaque image buffer/handle used between image adapters."""

    data: object = None


@dataclass(frozen=True)
class ArrayBufferVO:
    """Opaque numeric array buffer (e.g. numpy array) handle."""

    data: object = None


@dataclass(frozen=True)
class VideoWriterVO:
    """Opaque video writer handle."""

    handle: object = None


@dataclass(frozen=True)
class FrameBufferVO:
    """A single decoded/encoded video frame buffer."""

    data: object = None


@dataclass(frozen=True)
class OverlayBufferVO:
    """Opaque UI/visual overlay buffer."""

    data: object = None


@dataclass(frozen=True)
class CallbackVO:
    """A callable handler used by subscription-style protocols."""

    handler: object = None


@dataclass(frozen=True)
class ShapeTupleVO:
    """Multi-dimensional array shape (e.g. (h, w, c))."""

    dims: tuple = ()


@dataclass(frozen=True)
class LayerCollectionVO:
    """Ordered collection of composited layers."""

    items: tuple = ()


@dataclass(frozen=True)
class AssetIdVO:
    """Stable identifier for a media asset."""

    value: str = ""


@dataclass(frozen=True)
class MessageVO:
    """A human-readable log/message string value object."""

    value: str = ""


@dataclass(frozen=True)
class EventNameVO:
    """An event/channel name string value object."""

    value: str = ""


@dataclass(frozen=True)
class ScalarVO:
    """A generic numeric scalar (width, height, coordinate, opacity, ...)."""

    value: float = 0.0


@dataclass(frozen=True)
class CountVO:
    """A generic integer scalar (axis, ttl, index range bounds, ...)."""

    value: int = 0


@dataclass(frozen=True)
class ToggleVO:
    """A boolean flag value object (exists, parents, enabled, ...)."""

    value: bool = False


@dataclass(frozen=True)
class Bounds:
    """Spatial bounds of a layer or region within the canvas (FRD §2.1)."""

    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    angle_degrees: float = 0.0  # orientation of the major axis (oriented extent)

    @property
    def area(self) -> float:
        return float(self.width * self.height)


@dataclass(frozen=True)
class SourceVO:
    """Configuration source path or identifier."""

    value: str = ""


@dataclass(frozen=True)
class ConfigKeyVO:
    """Configuration key identifier."""

    value: str = ""


@dataclass(frozen=True)
class ConfigDataVO:
    """Configuration data payload."""

    data: dict = field(default_factory=dict)


@dataclass(frozen=True)
class DirectionVO:
    """Migration or operation direction (up/down)."""

    value: str = "up"


@dataclass(frozen=True)
class MarkerVO:
    """Time marker for elapsed time calculations."""

    value: float = 0.0
__all__ = [
    "BlendMode",
    "Bounds",
    "Duration",
    "FilePath",
    "FrameCount",
    "FrameRate",
    "Opacity",
    "Rect2D",
    "Uuid",
]

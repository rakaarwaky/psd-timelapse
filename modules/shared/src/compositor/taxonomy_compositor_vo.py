"""Consolidated taxonomy value objects for the compositor domain."""

from __future__ import annotations

import math
from collections import OrderedDict
from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum, StrEnum
from pathlib import Path

import numpy as np

from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameCount,
    FrameRate,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    ANIMATED_TEXTURE_TYPES,
    CANONICAL_ANIMATOR_HEIGHT,
    CANONICAL_ANIMATOR_WIDTH,
    DEFAULT_CAMERA_DISTANCE,
    DOCUMENT_LEFT_RATIO,
    DOCUMENT_RIGHT_RATIO,
    DOCUMENT_TOP_RATIO,
    LAYERS_PANEL_WIDTH_RATIO,
    MIN_LAYERS_PANEL_HEIGHT,
    SAFE_ZONE_FIT_FACTOR,
)
from modules.shared.src.system.taxonomy_system_vo import CodecVO, CrfVO, PresetVO

ColorTuple = tuple[int, int, int, int]


def validate_positive_size(size: tuple[float, float], message: str) -> None:
    """Reject a size whose width or height is not strictly positive."""
    if size[0] <= 0 or size[1] <= 0:
        raise ValueError(message)


# ─── Shared stateless helpers (DRY home for cross-utility logic) ────────────
# AES §7 forbids utility→utility imports, so pure helpers reused by multiple
# utilities live in taxonomy (the shared base layer every layer may import).


def as_float(value: object, default: float = 0.0) -> float:
    """Convert a value to float, returning a deterministic default on failure."""
    if isinstance(value, (int, float)):
        return float(value)
    return default


def clean_layer_name(raw: object) -> str:
    """Strip null-suffixed PSD layer names to their display form."""
    return str(raw).split("\x00", 1)[0]


def select_keyframe_at_frame(
    keyframes: Sequence[object], frame_index: int
) -> Mapping[str, object] | None:
    """Select the latest keyframe at or before frame_index."""
    selected: Mapping[str, object] | None = None
    for keyframe in keyframes:
        if not isinstance(keyframe, Mapping):
            continue
        if int(as_float(keyframe.get("frame"), 0.0)) <= frame_index:
            selected = keyframe
        else:
            break
    return selected


def validate_visible_range(visible_range: object) -> tuple[int, int] | None:
    """Validate and extract start/end frames from a visible range."""
    if not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
        return None
    return int(visible_range[0]), int(visible_range[1])


def is_layer_active_at_frame(
    manifest_layer: Mapping[str, object], frame_index: int
) -> bool:
    """Check whether an animated layer is inside its visible window at a frame."""
    animation_type = str(manifest_layer.get("animation_type", "none")).lower()
    if animation_type not in ANIMATED_TEXTURE_TYPES:
        return False
    validated = validate_visible_range(manifest_layer.get("visible_range", [0, 0]))
    if validated is None:
        return False
    start_frame, end_frame = validated
    return start_frame <= frame_index <= end_frame


def lru_lookup[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT], key: KeyT
) -> ValueT | None:
    """Return the cached value and refresh its recency, or None when absent."""
    value = cache.get(key)
    if value is not None:
        cache.move_to_end(key)
    return value


def lru_store[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT],
    key: KeyT,
    value: ValueT,
    limit: int,
) -> None:
    """Insert or refresh an entry, evicting least-recently-used items beyond limit."""
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > limit:
        cache.popitem(last=False)


def normalize(vector: np.ndarray) -> np.ndarray:
    """Return a unit vector for *vector*, raising on near-zero length."""
    length = float(np.linalg.norm(vector))
    if length <= 1e-9:
        raise ValueError("Camera vector must not have zero length")
    return vector / length


def look_at(camera: CameraState) -> np.ndarray:
    """Build a 4x4 view matrix placing the camera at *camera*."""
    position = np.array(
        [camera.position.x, camera.position.y, camera.position.z], dtype=np.float32
    )
    target = np.array(
        [camera.target.x, camera.target.y, camera.target.z], dtype=np.float32
    )
    up = np.array([camera.up.x, camera.up.y, camera.up.z], dtype=np.float32)
    forward = normalize(target - position)
    right = normalize(np.cross(forward, up))
    corrected_up = np.cross(right, forward)
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, :3] = right
    matrix[1, :3] = corrected_up
    matrix[2, :3] = -forward
    matrix[:3, 3] = -matrix[:3, :3] @ position
    return matrix


def perspective(camera: CameraState, output_size: tuple[int, int]) -> np.ndarray:
    """Build a 4x4 perspective projection matrix for *camera* and *output_size*."""
    width, height = output_size
    aspect = width / height
    field_of_view = 2.0 * np.arctan(36.0 / (2.0 * camera.focal_length))
    focal = 1.0 / np.tan(field_of_view / 2.0)
    near = camera.near_clip
    far = camera.far_clip
    matrix = np.zeros((4, 4), dtype=np.float32)
    matrix[0, 0] = focal / aspect
    matrix[1, 1] = focal
    matrix[2, 2] = (far + near) / (near - far)
    matrix[2, 3] = (2.0 * far * near) / (near - far)
    matrix[3, 2] = -1.0
    return matrix


def translation(position: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 translation matrix from *position*."""
    matrix = np.eye(4, dtype=np.float32)
    matrix[:3, 3] = np.array(position, dtype=np.float32)
    return matrix


def scale(scale_vec: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 non-uniform scale matrix from *scale_vec*."""
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, 0], matrix[1, 1], matrix[2, 2] = scale_vec
    return matrix


def rotation_xyz(rotation: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 rotation matrix from Euler angles *rotation* (degrees, XYZ order)."""
    rx, ry, rz = np.deg2rad(rotation)
    x_matrix = np.array(
        [
            [1, 0, 0, 0],
            [0, np.cos(rx), -np.sin(rx), 0],
            [0, np.sin(rx), np.cos(rx), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    y_matrix = np.array(
        [
            [np.cos(ry), 0, np.sin(ry), 0],
            [0, 1, 0, 0],
            [-np.sin(ry), 0, np.cos(ry), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    z_matrix = np.array(
        [
            [np.cos(rz), -np.sin(rz), 0, 0],
            [np.sin(rz), np.cos(rz), 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    return z_matrix @ y_matrix @ x_matrix


class QualityPreset(Enum):
    """Quality preset options for video encoding."""

    DRAFT = "draft"
    LOW = "low"
    PREVIEW = "preview"
    MEDIUM = "medium"
    HIGH = "high"
    PRODUCTION = "production"
    ULTRA = "ultra"


@dataclass(frozen=True)
class PsdToMp4Result:
    """Artifacts emitted by the end-to-end pipeline."""

    video_path: Path
    scripting_manifest_path: Path
    animator_manifest_path: Path
    total_frames: int
    fps: float


@dataclass(frozen=True)
class AspectRatio:
    """Video aspect ratio expressed as a width:height label."""

    value: str = "9:16"

    def __post_init__(self) -> None:
        """Reject empty aspect ratio labels."""
        if not self.value.strip():
            raise ValueError("aspect ratio is required")


@dataclass(frozen=True)
class RecordingParams:
    """Bundle of recording options an orchestrator passes to its encoder."""

    output_path: FilePath
    size: tuple[int, int]
    fps: FrameRate
    codec: CodecVO
    quality: str
    crf: CrfVO
    preset: PresetVO
    progress_callback: Callable[[dict[str, object]], None]
    target_frames: FrameCount
    aspect_ratio: AspectRatio
    config: EncodingConfig | None = None


# ── 3D Scene & Camera VOs ──


@dataclass(frozen=True)
class Vector3:
    """Position or direction in scene coordinates."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def add(self, other: Vector3) -> Vector3:
        """Return vector sum of this vector and another."""
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)


@dataclass(frozen=True)
class Scale3:
    """Independent scale for a scene object."""

    x: float = 1.0
    y: float = 1.0
    z: float = 1.0


@dataclass(frozen=True)
class Rotation3:
    """Euler rotation in degrees."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


@dataclass(frozen=True)
class SceneTransform:
    """World transform applied to a scene layer before camera projection."""

    position: Vector3 = Vector3()
    rotation: Rotation3 = Rotation3()
    scale: Scale3 = Scale3()


class SceneLayerKind(StrEnum):
    """Semantic layer categories used by the scene builder."""

    CANVAS = "canvas"
    MOCKUP = "mockup"
    DESIGN = "design"
    UI = "ui"
    CURSOR = "cursor"


@dataclass(frozen=True)
class SceneLayer:
    """Independent textured plane in the compositing scene."""

    layer_id: str
    name: str
    kind: SceneLayerKind
    texture_path: str
    transform: SceneTransform = SceneTransform()
    opacity: float = 1.0
    blend_mode: str = "normal"
    mask_texture_path: str | None = None
    visible: bool = True
    image_data: object | None = None

    def __post_init__(self) -> None:
        if not self.layer_id.strip():
            raise ValueError("Scene layer id must not be empty")
        if not self.name.strip():
            raise ValueError("Scene layer name must not be empty")
        if not 0.0 <= self.opacity <= 1.0:
            raise ValueError("Scene layer opacity must be between 0 and 1")


@dataclass(frozen=True)
class CameraState:
    """Perspective camera state used for one rendered frame."""

    position: Vector3 = Vector3(0.0, 0.0, DEFAULT_CAMERA_DISTANCE)
    target: Vector3 = Vector3()
    up: Vector3 = Vector3(0.0, 1.0, 0.0)
    focal_length: float = 52.0
    near_clip: float = 0.1
    far_clip: float = 10000.0

    def __post_init__(self) -> None:
        if self.focal_length <= 0.0:
            raise ValueError("Camera focal length must be positive")
        if self.near_clip <= 0.0 or self.far_clip <= self.near_clip:
            raise ValueError("Camera clip range is invalid")


@dataclass(frozen=True)
class SceneFrame:
    """All independent layers needed to render a single frame."""

    layers: tuple[SceneLayer, ...]
    camera: CameraState
    output_size: tuple[int, int]
    frame_index: int
    clip_bounds: tuple[float, float, float, float] | None = None

    def __post_init__(self) -> None:
        validate_positive_size(
            self.output_size, "Scene frame output size must be positive"
        )
        if self.frame_index < 0:
            raise ValueError("Scene frame index must not be negative")


# ── Canvas Mapping & Camera Motion VOs ──


@dataclass(frozen=True)
class CanvasRect:
    """Axis-aligned rectangle in canvas coordinates."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        """Width of the rectangle."""
        return self.right - self.left

    @property
    def height(self) -> float:
        """Height of the rectangle."""
        return self.bottom - self.top


@dataclass(frozen=True)
class ScreenSpaceTransform:
    """Shared native-scene to output transform for artwork and interaction overlays."""

    source_bounds: tuple[float, float, float, float]
    safe_rect: tuple[float, float, float, float]
    pixels_per_scene: float

    @classmethod
    def from_source_bounds(
        cls,
        source_bounds: tuple[float, float, float, float],
        safe_rect: tuple[float, float, float, float],
        fit_factor: float = SAFE_ZONE_FIT_FACTOR,
    ) -> ScreenSpaceTransform:
        """Create transform from source bounds and safe rectangle."""
        cls._validate_fit_factor(fit_factor)
        source_width = source_bounds[2] - source_bounds[0]
        source_height = source_bounds[3] - source_bounds[1]
        safe_width = safe_rect[2] - safe_rect[0]
        safe_height = safe_rect[3] - safe_rect[1]
        cls._validate_source_dimensions(source_width, source_height)
        cls._validate_safe_dimensions(safe_width, safe_height)
        return cls(
            source_bounds=source_bounds,
            safe_rect=safe_rect,
            pixels_per_scene=min(
                safe_width / source_width, safe_height / source_height
            ) * fit_factor,
        )

    @staticmethod
    def _validate_fit_factor(fit_factor: float) -> None:
        """Ensure fit factor is within valid range."""
        if fit_factor <= 0.0 or fit_factor > 1.0:
            raise ValueError("Fit factor must be in (0.0, 1.0]")

    @staticmethod
    def _validate_source_dimensions(width: float, height: float) -> None:
        """Ensure source bounds have positive dimensions."""
        validate_positive_size(
            (width, height), "Source bounds must have positive dimensions"
        )

    @staticmethod
    def _validate_safe_dimensions(width: float, height: float) -> None:
        """Ensure safe rectangle has positive dimensions."""
        if width <= 0.0 or height <= 0.0:
            raise ValueError("Safe rectangle must have positive dimensions")

    @property
    def source_center(self) -> tuple[float, float]:
        """Center point of the source bounds."""
        return (
            (self.source_bounds[0] + self.source_bounds[2]) / 2.0,
            (self.source_bounds[1] + self.source_bounds[3]) / 2.0,
        )

    @property
    def target_center(self) -> tuple[float, float]:
        """Center point of the target safe rectangle."""
        return (
            (self.safe_rect[0] + self.safe_rect[2]) / 2.0,
            (self.safe_rect[1] + self.safe_rect[3]) / 2.0,
        )

    def native_to_output(self, point: tuple[float, float]) -> tuple[float, float]:
        """Map native extracted-scene coordinates to the safe-zone output plane."""
        source_center = self.source_center
        target_center = self.target_center
        return (
            target_center[0] + (point[0] - source_center[0]) * self.pixels_per_scene,
            target_center[1] + (point[1] - source_center[1]) * self.pixels_per_scene,
        )

    def native_size_to_output(self, size: tuple[int, int]) -> tuple[int, int]:
        """Scale a native texture size using the same cursor/artwork transform."""
        return (
            max(1, round(size[0] * self.pixels_per_scene)),
            max(1, round(size[1] * self.pixels_per_scene)),
        )


@dataclass(frozen=True)
class CanvasMapping:
    """Shared 9:16 mapping for extracted layers, UI, camera, and overlays."""

    output_size: tuple[int, int]
    scene_size: tuple[int, int]
    scene_origin: tuple[int, int]
    document_rect: CanvasRect

    @classmethod
    def from_scene_bounds(
        cls,
        output_size: tuple[int, int],
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        document_rect: CanvasRect | None = None,
    ) -> CanvasMapping:
        """Create mapping from scene bounds with optional document rectangle."""
        width, height = output_size
        panel_height = max(MIN_LAYERS_PANEL_HEIGHT, width * LAYERS_PANEL_WIDTH_RATIO)
        resolved_document_rect = document_rect or CanvasRect(
            left=width * DOCUMENT_LEFT_RATIO,
            top=height * DOCUMENT_TOP_RATIO,
            right=width * DOCUMENT_RIGHT_RATIO,
            bottom=height - panel_height,
        )
        return cls(
            output_size=output_size,
            scene_size=scene_size,
            scene_origin=scene_origin,
            document_rect=resolved_document_rect,
        )

    @property
    def output_width(self) -> int:
        """Width of the output frame."""
        return self.output_size[0]

    @property
    def output_height(self) -> int:
        """Height of the output frame."""
        return self.output_size[1]

    @property
    def ui_scale(self) -> float:
        """Scale factor for UI elements."""
        scene_width, scene_height = self.scene_size
        aspect = self.output_width / self.output_height
        visible_height = max(scene_height, scene_width / aspect)
        return visible_height / self.output_height

    @property
    def scene_fit_scale(self) -> float:
        """Scale factor to fit the scene in the output."""
        scene_width, scene_height = self.scene_size
        return min(
            self.document_rect.width * self.ui_scale / max(scene_width, 1),
            self.document_rect.height * self.ui_scale / max(scene_height, 1),
        ) * 0.92

    @property
    def canvas_scale(self) -> float:
        """Alias for UI scale."""
        return self.ui_scale

    def animator_delta(self, point: tuple[float, float]) -> tuple[float, float]:
        """Convert animator coordinates to scene delta."""
        scene_width, scene_height = self.scene_size
        return (
            (point[0] - CANONICAL_ANIMATOR_WIDTH / 2.0)
            * scene_width / CANONICAL_ANIMATOR_WIDTH,
            (point[1] - CANONICAL_ANIMATOR_HEIGHT / 2.0)
            * scene_height / CANONICAL_ANIMATOR_HEIGHT,
        )

    def scene_to_output(self, point: tuple[float, float]) -> tuple[float, float]:
        """Map scene coordinates to output coordinates."""
        origin_x, origin_y = self.scene_origin
        scene_width, scene_height = self.scene_size
        return (
            self.document_rect.left
            + (point[0] - origin_x) / max(scene_width, 1) * self.document_rect.width,
            self.document_rect.top
            + (point[1] - origin_y) / max(scene_height, 1) * self.document_rect.height,
        )

    def output_to_scene(self, point: tuple[float, float]) -> Vector3:
        """Map output coordinates to scene coordinates."""
        origin_x, origin_y = self.scene_origin
        return Vector3(
            origin_x
            + (point[0] - self.document_rect.left)
            / max(self.document_rect.width, 1.0) * self.scene_size[0],
            origin_y
            + (point[1] - self.document_rect.top)
            / max(self.document_rect.height, 1.0) * self.scene_size[1],
            0.0,
        )

    def scene_to_world(self, point: tuple[float, float]) -> Vector3:
        """Map scene coordinates to world coordinates."""
        scene_width, scene_height = self.scene_size
        origin_x, origin_y = self.scene_origin
        return Vector3(
            (point[0] - origin_x - scene_width / 2.0) * self.scene_fit_scale,
            (scene_height / 2.0 - (point[1] - origin_y)) * self.scene_fit_scale,
            0.0,
        )

    def safe_zone_world_scale(
        self,
        pixels_per_scene: float,
        camera: CameraState,
        reference_plane_z: float = 31.0,
    ) -> float:
        """World scale mapping native scene units to the Photoshop safe zone."""
        if pixels_per_scene <= 0.0:
            raise ValueError("Safe-zone pixels-per-scene must be positive")
        depth = camera.position.z - reference_plane_z
        if depth <= 0.0:
            raise ValueError("Reference plane must be in front of the camera")
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * camera.focal_length))
        focal = 1.0 / math.tan(field_of_view / 2.0)
        pixels_per_world_unit = (focal * self.output_height) / (2.0 * depth)
        return pixels_per_scene / pixels_per_world_unit

    def clip_bounds_world(self) -> tuple[float, float, float, float]:
        """Clip bounds in world coordinates."""
        return (
            (self.document_rect.left - self.output_width / 2.0) * self.ui_scale,
            (self.output_height / 2.0 - self.document_rect.bottom) * self.ui_scale,
            (self.document_rect.right - self.output_width / 2.0) * self.ui_scale,
            (self.output_height / 2.0 - self.document_rect.top) * self.ui_scale,
        )


@dataclass(frozen=True)
class CameraKeyframe:
    """One After Effects-style camera pose keyframe."""

    frame_index: int
    pan_x: float = 0.0
    pan_y: float = 0.0
    tilt_x_degrees: float = 0.0
    tilt_y_degrees: float = 0.0
    zoom: float = 1.0

    def __post_init__(self) -> None:
        numeric_values = (
            self.pan_x,
            self.pan_y,
            self.tilt_x_degrees,
            self.tilt_y_degrees,
            self.zoom,
        )
        if self.frame_index < 0:
            raise ValueError("Camera keyframe frame index must not be negative")
        if not all(math.isfinite(value) for value in numeric_values):
            raise ValueError("Camera keyframe values must be finite")
        if self.zoom <= 0.0:
            raise ValueError("Camera keyframe zoom must be positive")


@dataclass(frozen=True)
class CameraMotion:
    """Ordered camera keyframes with deterministic linear interpolation."""

    keyframes: tuple[CameraKeyframe, ...] = ()

    def __post_init__(self) -> None:
        if not self.keyframes:
            raise ValueError("Camera motion requires at least one keyframe")
        frame_indices = tuple(keyframe.frame_index for keyframe in self.keyframes)
        if frame_indices != tuple(sorted(frame_indices)):
            raise ValueError("Camera keyframes must be sorted by frame index")
        if len(set(frame_indices)) != len(frame_indices):
            raise ValueError("Camera keyframe frame indices must be unique")

    def sample(self, frame_index: int) -> CameraKeyframe:
        """Sample camera parameters at the requested frame index."""
        if not self.keyframes:
            return CameraKeyframe(frame_index=frame_index)
        if frame_index <= self.keyframes[0].frame_index:
            return self.keyframes[0]
        if frame_index >= self.keyframes[-1].frame_index:
            return self.keyframes[-1]
        return self._interpolate_keyframe(frame_index)

    def _interpolate_keyframe(self, frame_index: int) -> CameraKeyframe:
        """Interpolate camera parameters between keyframes."""
        for index in range(len(self.keyframes) - 1):
            start = self.keyframes[index]
            end = self.keyframes[index + 1]
            if start.frame_index <= frame_index <= end.frame_index:
                return self._interpolate_pair(start, end, frame_index)
        return CameraKeyframe(frame_index=frame_index)

    def _interpolate_pair(
        self,
        start: CameraKeyframe,
        end: CameraKeyframe,
        frame_index: int,
    ) -> CameraKeyframe:
        """Linearly interpolate between two camera keyframes."""
        span = float(end.frame_index - start.frame_index)
        fraction = 0.0 if span <= 0.0 else float(frame_index - start.frame_index) / span
        return CameraKeyframe(
            frame_index=frame_index,
            pan_x=start.pan_x + (end.pan_x - start.pan_x) * fraction,
            pan_y=start.pan_y + (end.pan_y - start.pan_y) * fraction,
            tilt_x_degrees=start.tilt_x_degrees
            + (end.tilt_x_degrees - start.tilt_x_degrees) * fraction,
            tilt_y_degrees=start.tilt_y_degrees
            + (end.tilt_y_degrees - start.tilt_y_degrees) * fraction,
            zoom=start.zoom + (end.zoom - start.zoom) * fraction,
        )


# ── Layer VOs ──


@dataclass(frozen=True)
class LayerName:
    """Human-readable layer name value object."""

    value: str = "Layer"

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            object.__setattr__(self, "value", "Unnamed")

    @property
    def display_name(self) -> str:
        """Display name truncated to 50 characters."""
        return self.value.strip()[:50]


@dataclass(frozen=True)
class LayerCount:
    """Number of layers in a composition."""

    count: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "count", max(0, self.count))


@dataclass(frozen=True)
class LayerPosition:
    """Layer position in world space (pixels)."""

    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class LayerOpacity:
    """Layer opacity value (0.0 = transparent, 1.0 = opaque)."""

    value: float = 1.0


# ── Visual & UI VOs ──


@dataclass(frozen=True)
class BorderValue:
    """Border configuration for visual elements."""

    width: int = 0
    color: ColorTuple = (0, 0, 0, 255)
    style: str = "solid"


@dataclass(frozen=True)
class FrameBuffer:
    """Metadata for one compositor frame buffer."""

    width: int
    height: int
    frame_index: int
    layer_count: int


class RenderPass(Enum):
    """Render pass types."""

    BASE = "base"
    BLEND = "blend"
    CURSOR = "cursor"
    UI = "ui"
    FINAL = "final"


class CursorStyle(Enum):
    """Visual cursor style options."""

    DEFAULT = "default"
    HAND = "hand"
    BRUSH = "brush"
    TEXT = "text"
    CROSSHAIR = "crosshair"
    WAIT = "wait"


@dataclass(frozen=True)
class CursorTrailPoint:
    """Single point in the cursor trail history."""

    position: tuple[float, float]
    frame: int
    opacity: float = 1.0
    size: float = 1.0


class OverlayType(Enum):
    """Types of UI overlay elements for the output video."""

    LABEL = "label"
    PROGRESS_BAR = "progress_bar"
    WATERMARK = "watermark"
    ANNOTATION = "annotation"
    FRAME_COUNTER = "frame_counter"
    BRUSH_INDICATOR = "brush_indicator"
    CUSTOM = "custom"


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


@dataclass(frozen=True)
class OverlayContent:
    """Content payload for a UI overlay."""

    text: str = ""
    font_size: int = 14
    color: ColorTuple = (255, 255, 255, 255)
    icon: str | None = None
    data: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True)
class InteractionFrameContext:
    """Run-static context for rendering cursor/brush interaction overlays."""

    output_size: tuple[int, int]
    scene_size: tuple[int, int]
    scene_origin: tuple[int, int]
    document_rect: tuple[int, int, int, int]
    texture_dir: Path
    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    manifest_layers: list[dict[str, object]]
    animator_layers: dict[str, object]
    screen_transform: ScreenSpaceTransform | None = None
    canvas_mapping: CanvasMapping | None = None


@dataclass(frozen=True)
class TrailConfig:
    """Default cursor trail configuration."""

    max_length: int = 50
    fade_speed: float = 0.05
    min_opacity: float = 0.05

    @property
    def is_disabled(self) -> bool:
        """Whether the trail is disabled."""
        return self.max_length <= 0 or self.fade_speed <= 0.0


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
        """Whether this is a top-layer overlay."""
        return self.default_layer_order >= 100


@dataclass(frozen=True)
class EncodingConfig:
    """Configuration for video encoding."""

    codec: str = "libx264"
    crf: int = 18
    preset: str = "medium"
    pixel_format: str = "yuv420p"

    @classmethod
    def from_quality(
        cls, quality: QualityPreset, codec: str = "libx264"
    ) -> EncodingConfig:
        """Create config from quality preset."""
        preset_map = {
            QualityPreset.LOW: ("low", 28),
            QualityPreset.MEDIUM: ("medium", 23),
            QualityPreset.HIGH: ("high", 18),
            QualityPreset.ULTRA: ("ultra", 0),
        }
        preset_name, crf = preset_map.get(quality, ("high", 18))
        return cls(codec=codec, crf=crf, preset=preset_name)


__all__ = [
    "AspectRatio",
    "BorderValue",
    "CameraKeyframe",
    "CameraMotion",
    "CameraState",
    "CanvasMapping",
    "CanvasRect",
    "ColorTuple",
    "CursorStyle",
    "CursorTrailPoint",
    "EncodingConfig",
    "FrameBuffer",
    "InteractionFrameContext",
    "LayerCount",
    "LayerName",
    "LayerOpacity",
    "LayerPosition",
    "OverlayAnchor",
    "OverlayConfig",
    "OverlayContent",
    "OverlayType",
    "PsdToMp4Result",
    "QualityPreset",
    "RecordingParams",
    "RenderPass",
    "Rotation3",
    "Scale3",
    "SceneFrame",
    "SceneLayer",
    "SceneLayerKind",
    "SceneTransform",
    "ScreenSpaceTransform",
    "TrailConfig",
    "Vector3",
    "as_float",
    "clean_layer_name",
    "is_layer_active_at_frame",
    "look_at",
    "lru_lookup",
    "lru_store",
    "normalize",
    "perspective",
    "rotation_xyz",
    "scale",
    "select_keyframe_at_frame",
    "translation",
    "validate_positive_size",
    "validate_visible_range",
]

"""Consolidated taxonomy value objects for the compositor domain."""

from __future__ import annotations

import math
from collections import OrderedDict
from collections.abc import Callable, Hashable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum, StrEnum
from pathlib import Path
from typing import Final, Protocol

from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.taxonomy_compositor_constant import (
    ANIMATED_TEXTURE_TYPES,
    CANONICAL_ANIMATOR_HEIGHT,
    CANONICAL_ANIMATOR_WIDTH,
    DEFAULT_CAMERA_DISTANCE,
    DEFAULT_FOCAL_LENGTH,
    DOCUMENT_LEFT_RATIO,
    DOCUMENT_RIGHT_RATIO,
    DOCUMENT_TOP_RATIO,
    LAYERS_PANEL_WIDTH_RATIO,
    MIN_LAYERS_PANEL_HEIGHT,
    SAFE_ZONE_FIT_FACTOR,
)

ColorTuple = tuple[int, int, int, int]


def validate_positive_size(size: tuple[float, float], message: str) -> None:
    """Reject a size whose width or height is not strictly positive."""
    if size[0] <= 0 or size[1] <= 0:
        raise ValueError(message)


# ─── Shared stateless helpers (DRY home for cross-utility logic) ────────────


def as_float(value: object, default: float = 0.0) -> float:
    """Convert a value to float, returning a deterministic default on failure."""
    if isinstance(value, (int, float)):
        return float(value)
    return default


def clean_layer_name(raw: object) -> str:
    """Strip null-suffixed PSD layer names to their display form."""
    return LayerName.clean(raw)


def animation_type_of(manifest_layer: Mapping[str, object]) -> str:
    """Return the lowercase animation type a manifest layer declares."""
    return str(manifest_layer.get("animation_type", "none")).lower()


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


class RasterLike(Protocol):
    """The structural surface a cached raster must expose for byte accounting.

    ``size`` is declared read-only because PIL exposes it as a property, and a
    writable protocol attribute would not be satisfied by that read-only one.
    """

    @property
    def size(self) -> tuple[int, int]: ...

    def getbands(self) -> tuple[str, ...]: ...


def raster_bytes(raster: RasterLike) -> int:
    """Return the resident byte size of one uncompressed raster image.

    Duck-typed on purpose: PIL ``Image.Image`` satisfies it, so the cache helpers
    do not have to import an imaging library into the taxonomy layer.
    """
    width, height = raster.size
    return width * height * len(raster.getbands())


def lru_store_bounded[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT],
    key: KeyT,
    value: ValueT,
    limit: int,
    max_bytes: int,
    sizeof: Callable[[ValueT], int],
) -> None:
    """Insert one entry, evicting least-recently-used items past either budget.

    An entry-count budget alone cannot bound memory: the cached values are images
    whose size varies by orders of magnitude with the document and output
    resolution. The byte budget is what makes the worst case predictable, so both
    are enforced on every insert and the oldest entries leave first.

    The running byte total lives ON the cache (``_lru_tracked_bytes`` alongside
    ``_lru_tracked_count``) instead of being re-summed per insert: re-scanning
    every resident entry made each of the per-frame registry inserts
    O(resident entries) — repeated image-size inspection for a total that only
    changes by the inserted, replaced, or evicted entries. Accounting rules:

    - a replacement subtracts the evicted entry's re-priced size first, so a
      value is never counted twice (or dropped, as double-counting forced);
    - an eviction subtracts what the pop freed — an entry nobody can price
      frees zero bytes and the loop keeps evicting until the measurable
      bytes fit (or the cache empties);
    - a cache whose ``len`` no longer matches the recorded count was mutated
      from outside these helpers (tests seeding a store, a legacy code path),
      so the total is distrusted and rebuilt from a full scan before it is
      trusted again — correctness first, with the fast path kept for the
      steady state where every mutation flows through this function.

    ``sizeof`` is assumed stable while an entry is resident (image dimensions
    do not change in place); a value priced differently later re-syncs on the
    next count-changing insert.
    """
    tracked_total = getattr(cache, "_lru_tracked_bytes", None)
    tracked_count = getattr(cache, "_lru_tracked_count", None)
    if not isinstance(tracked_total, int) or tracked_count != len(cache):
        tracked_total = sum(sizeof(item) for item in cache.values())
    previous = cache.pop(key, None)
    if previous is not None:
        tracked_total -= sizeof(previous)
    tracked_total += sizeof(value)
    cache[key] = value
    cache.move_to_end(key)
    while cache and (len(cache) > limit or tracked_total > max_bytes):
        _, dropped = cache.popitem(last=False)
        tracked_total -= sizeof(dropped)
    try:
        cache._lru_tracked_bytes = tracked_total  # type: ignore[attr-defined]
        cache._lru_tracked_count = len(cache)  # type: ignore[attr-defined]
    except AttributeError:
        # A mapping type that refuses attributes (a plain dict) simply keeps
        # the legacy rescan path: every call rebuilds the total from scratch.
        pass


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


# Default plane center for full-frame camera projection (origin in scene space).
DEFAULT_PLANE_CENTER: Final[Vector3] = Vector3()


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
    focal_length: float = DEFAULT_FOCAL_LENGTH
    near_clip: float = 10.0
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
            pixels_per_scene=min(safe_width / source_width, safe_height / source_height)
            * fit_factor,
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
        """World scale factor for UI elements."""
        default_camera = CameraState(
            position=Vector3(0.0, 0.0, DEFAULT_CAMERA_DISTANCE),
            focal_length=DEFAULT_FOCAL_LENGTH,
        )
        return self.safe_zone_world_scale(1.0, default_camera, reference_plane_z=31.0)

    @property
    def scene_fit_scale(self) -> float:
        """Scale factor to fit the scene in the output."""
        scene_width, scene_height = self.scene_size
        return (
            min(
                self.document_rect.width / max(scene_width, 1),
                self.document_rect.height / max(scene_height, 1),
            )
            * 0.92
        )

    @property
    def canvas_scale(self) -> float:
        """Alias for UI scale."""
        return self.ui_scale

    def output_plane_world_scale(
        self,
        camera: CameraState | None = None,
        plane_z: float = 31.0,
    ) -> float:
        """World scale mapping output-sized (9:16) texture units to camera projection."""
        cam = camera or CameraState(
            position=Vector3(0.0, 0.0, DEFAULT_CAMERA_DISTANCE),
            focal_length=DEFAULT_FOCAL_LENGTH,
        )
        return self.safe_zone_world_scale(1.0, cam, reference_plane_z=plane_z)

    def animator_delta(self, point: tuple[float, float]) -> tuple[float, float]:
        """Convert animator coordinates to scene delta."""
        scene_width, scene_height = self.scene_size
        return (
            (point[0] - CANONICAL_ANIMATOR_WIDTH / 2.0)
            * scene_width
            / CANONICAL_ANIMATOR_WIDTH,
            (point[1] - CANONICAL_ANIMATOR_HEIGHT / 2.0)
            * scene_height
            / CANONICAL_ANIMATOR_HEIGHT,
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
            / max(self.document_rect.width, 1.0)
            * self.scene_size[0],
            origin_y
            + (point[1] - self.document_rect.top)
            / max(self.document_rect.height, 1.0)
            * self.scene_size[1],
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

    def animator_keyframe_delta(
        self,
        keyframe: Mapping[str, object],
        manifest_layer: Mapping[str, object],
    ) -> tuple[float, float]:
        """Return a keyframe's Base Canvas px displacement from its layer bounds center.

        Contract (locked centrally — PRD 2.4 coordinate ownership): animator
        motion keyframe x,y are explicit per-frame positions in Base Canvas
        Coordinates — absolute PIXELS, never normalized [0..1] fractions. The
        Animator manifest VO carries no unit field and both producers (brush
        sweep, drag path) write px — drag start keyframes deliberately land
        outside the canvas edge — so the space cannot be sniffed per frame.
        This is the single owner of the px->scene-delta formula consumed by
        the Design Mockup and Interaction UI capabilities; a consumer must
        not re-derive it. Malformed (non-numeric or non-finite) positions
        raise instead of silently mis-mapping.

        Only ``drag`` layers translate their plane — a brush layer reveals in
        place and its motion keyframes describe the sweep frontier, not a
        displacement — so non-drag types return a zero delta for both
        consumers.
        """
        if str(manifest_layer.get("animation_type", "none")).lower() != "drag":
            return (0.0, 0.0)
        bounds = manifest_layer.get("bounds", {})
        if isinstance(bounds, Mapping):
            center_x = (
                as_float(bounds.get("x"), default=0.0)
                + as_float(bounds.get("width"), default=0.0) / 2.0
            )
            center_y = (
                as_float(bounds.get("y"), default=0.0)
                + as_float(bounds.get("height"), default=0.0) / 2.0
            )
        else:
            center_x, center_y = 0.0, 0.0
        return (
            self._keyframe_axis_position(keyframe, "x", center_x) - center_x,
            self._keyframe_axis_position(keyframe, "y", center_y) - center_y,
        )

    @staticmethod
    def _keyframe_axis_position(
        keyframe: Mapping[str, object], axis: str, bounds_center: float
    ) -> float:
        """Validate one keyframe position axis as a finite Base Canvas pixel number."""
        raw = keyframe.get(axis, bounds_center)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise TypeError(
                f"Animator keyframe '{axis}' must be a Base Canvas pixel "
                f"number, got {raw!r}"
            )
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError(f"Animator keyframe '{axis}' must be finite, got {value}")
        return value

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

    def clip_bounds_world(
        self, camera: CameraState | None = None
    ) -> tuple[float, float, float, float]:
        """Clip bounds in world coordinates."""
        scale = self.output_plane_world_scale(camera, plane_z=31.0)
        return (
            (self.document_rect.left - self.output_width / 2.0) * scale,
            (self.output_height / 2.0 - self.document_rect.bottom) * scale,
            (self.document_rect.right - self.output_width / 2.0) * scale,
            (self.output_height / 2.0 - self.document_rect.top) * scale,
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


@dataclass(frozen=True)
class CameraTimeline:
    """Scene-scoped animated-layer timeline sampled by every frame's camera.

    ``compute_frame_camera_state`` used to re-parse every manifest layer's
    animation type and visible range on each frame — an O(frames x layers)
    rebuild of data that cannot change inside one immutable scene, and again
    during the intro recursion. Building the validated timeline once (at scene
    preparation) and passing it to per-frame sampling turns that into one
    parse per scene while keeping random-access frame rendering identical.

    ``animated`` holds ``(manifest index, start, end)`` for every layer whose
    ``animation_type`` is not ``none``; ``final_*`` carries the last shot's
    range the outro pull-back derives from.
    """

    animated: tuple[tuple[int, int, int], ...] = ()
    final_end_frame: int | None = None
    final_layer_idx: int = 0
    final_layer_range: tuple[int, int] | None = None

    @classmethod
    def from_manifest_layers(
        cls, manifest_layers: Sequence[Mapping[str, object]]
    ) -> CameraTimeline:
        """Parse animation types and visible ranges once for a whole scene."""
        animated: list[tuple[int, int, int]] = []
        for idx, layer in enumerate(manifest_layers):
            if str(layer.get("animation_type", "none")).lower() != "none":
                raw_vr = layer.get("visible_range")
                vr = (
                    raw_vr
                    if isinstance(raw_vr, (list, tuple)) and len(raw_vr) == 2
                    else [0, 999999]
                )
                animated.append((idx, int(vr[0]), int(vr[1])))
        frozen = tuple(animated)
        final_end_frame = max((end for _, _, end in frozen), default=None)
        final_layer_idx = next(
            (idx for idx, _, end in frozen if end == final_end_frame),
            frozen[-1][0] if frozen else 0,
        )
        final_layer_range: tuple[int, int] | None = None
        if frozen:
            raw_final = manifest_layers[final_layer_idx].get("visible_range")
            if isinstance(raw_final, (list, tuple)) and len(raw_final) == 2:
                final_layer_range = (int(raw_final[0]), int(raw_final[1]))
        return cls(frozen, final_end_frame, final_layer_idx, final_layer_range)


# ── Layer VOs ──


@dataclass(frozen=True)
class RootLayerRecord:
    """One extracted root layer: stable id, pixels, visibility, and display name.

    The extraction map values a raw image alongside its stable ``layer_id`` and
    visibility flag so consumers can resolve by the Scripting manifest id and
    skip hidden layers instead of failing (review/3 BE-003/BE-004).
    """

    layer_id: str
    bbox: tuple[int, int, int, int]
    image: object
    is_visible: bool
    display_name: str


@dataclass(frozen=True)
class LayerName:
    """Human-readable layer name value object."""

    value: str = "Layer"

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            object.__setattr__(self, "value", "Unnamed")

    @staticmethod
    def clean(raw: object) -> str:
        """Strip null-suffixed PSD layer names to their display form."""
        return str(raw).split("\x00", 1)[0]

    @property
    def display_name(self) -> str:
        """Return the name whitespace-trimmed; the row owns the display cut."""
        return self.value.strip()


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
    camera_state: CameraState | None = None
    frame_planes: Mapping[str, SceneLayer] | None = None
    """Live per-frame design planes by layer id; required together with
    ``camera_state`` so cursor/brush anchors project through the same camera
    as the artwork (falling back to the static screen mapping is legacy)."""


@dataclass(frozen=True)
class CompositedSceneVO:
    """Immutable run-static scene description produced by ``prepare_scene``."""

    source_path: Path
    scripting_manifest_path: Path
    animator_manifest_path: Path
    total_frames: int
    fps: float
    output_size: tuple[int, int]
    scene_tex_dir: Path
    manifest_layers: list[dict[str, object]]
    animator_layers: dict[str, object]
    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    canvas_size: tuple[int, int]
    scene_origin: tuple[int, int]
    design_mockup_layers: tuple[SceneLayer, ...]
    background_plane: SceneLayer
    canvas_plane: SceneLayer
    runtime_document_rect: tuple[int, int, int, int]
    doc_canvas_rect: CanvasRect
    screen_transform: ScreenSpaceTransform
    mapping: CanvasMapping
    camera_distance: float
    scene_fit_scale: float
    ui_scale: float
    canvas_scale: float
    interaction_scale: float

    def __post_init__(self) -> None:
        """Validate timeline and output invariants for one composited scene."""
        validate_positive_size(
            self.output_size, "Composited scene output size must be positive"
        )
        if self.total_frames <= 0:
            raise ValueError("Composited scene requires a positive frame count")
        if self.fps <= 0:
            raise ValueError("Composited scene requires a positive frame rate")


# ── AES402 single-entry-point envelopes ──────────────────────────────────────


class CompositorOperationVO(str, Enum):
    """Request verbs the Compositor aggregate dispatches on."""

    PREPARE_SCENE = "prepare_scene"
    ITER_FRAMES = "iter_frames"
    SET_PROGRESS_CALLBACK = "set_progress_callback"
    CANCEL = "cancel"
    GET_ACTIVE = "get_active"
    GET_STAGE = "get_stage"


@dataclass(frozen=True)
class CompositorRequestVO:
    """One requested Compositor verb and its operands."""

    operation: CompositorOperationVO = CompositorOperationVO.PREPARE_SCENE
    psd_path: Path | None = None
    work_dir: Path | None = None
    scene: CompositedSceneVO | None = None
    progress_callback: Callable[[PipelineProgress], None] | None = None


@dataclass(frozen=True)
class CompositorResponseVO:
    """Envelope wrapping the concrete value each Compositor verb returns."""

    operation: CompositorOperationVO
    scene: CompositedSceneVO | None = None
    frame_stream: object | None = None
    active: bool = False
    stage: PipelineStage | None = None


__all__ = [
    "DEFAULT_PLANE_CENTER",
    "BorderValue",
    "CameraKeyframe",
    "CameraMotion",
    "CameraState",
    "CameraTimeline",
    "CanvasMapping",
    "CanvasRect",
    "ColorTuple",
    "CompositedSceneVO",
    "CompositorOperationVO",
    "CompositorRequestVO",
    "CompositorResponseVO",
    "CursorStyle",
    "CursorTrailPoint",
    "FrameBuffer",
    "InteractionFrameContext",
    "LayerCount",
    "LayerName",
    "LayerOpacity",
    "LayerPosition",
    "OverlayAnchor",
    "OverlayContent",
    "OverlayType",
    "RasterLike",
    "RenderPass",
    "RootLayerRecord",
    "Rotation3",
    "Scale3",
    "SceneFrame",
    "SceneLayer",
    "SceneLayerKind",
    "SceneTransform",
    "ScreenSpaceTransform",
    "Vector3",
    "animation_type_of",
    "as_float",
    "clean_layer_name",
    "is_layer_active_at_frame",
    "lru_lookup",
    "lru_store",
    "lru_store_bounded",
    "raster_bytes",
    "select_keyframe_at_frame",
    "validate_positive_size",
    "validate_visible_range",
]

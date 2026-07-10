# PURPOSE: Camera entity with pan/zoom/viewport transform

from dataclasses import dataclass, field
from typing import TypeAlias
import math

# Sibling imports (vertical slice - from taxonomy_animator_camera_vo)
from .taxonomy_animator_camera_vo import (
    WorldCoordinate,
    RotationAngle,
    ZoomLevel,
    ViewportDimensions,
    CameraConfig,
)

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import (
    FrameCount,
    Duration,
    EasingType,
    Keyframe,
)

# ── Entity-local type aliases (wrap primitives per AES401) ──
PixelOffset: TypeAlias = float
WorldDimension: TypeAlias = float
Coordinate: TypeAlias = float


# ── Camera Sequence ──


@dataclass
class CameraSequence:
    """Complete camera animation for the timelapse."""

    keyframes: list[Keyframe]
    total_frames: FrameCount
    canvas_dimensions: ViewportDimensions


# ── Camera Action ──


@dataclass(frozen=True)
class CameraAction:
    """Discrete camera movement event in the timeline."""

    start_time: Duration
    duration: Duration
    start_position: WorldCoordinate
    end_position: WorldCoordinate
    start_zoom: ZoomLevel
    end_zoom: ZoomLevel
    easing: EasingType = EasingType.LINEAR
    label: str | None = None

    @property
    def end_time(self) -> Duration:
        return Duration(seconds=self.start_time.seconds + self.duration.seconds)

    @property
    def is_static(self) -> bool:
        return bool(
            self.start_position == self.end_position
            and self.start_zoom == self.end_zoom
        )

    @property
    def is_zoom_only(self) -> bool:
        return bool(
            self.start_position == self.end_position
            and self.start_zoom != self.end_zoom
        )

    def get_progress_at(self, time_val: Duration) -> Coordinate:
        if time_val.seconds <= self.start_time.seconds:
            return 0.0
        if time_val.seconds >= self.end_time.seconds:
            return 1.0
        return (time_val.seconds - self.start_time.seconds) / self.duration.seconds


# ── Camera Entity (Runtime) ──


@dataclass
class CameraEntity:
    """Runtime camera entity managing viewport navigation."""

    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    zoom: ZoomLevel = field(default_factory=ZoomLevel)
    rotation: RotationAngle = field(default_factory=RotationAngle)
    viewport: ViewportDimensions = field(default_factory=ViewportDimensions)
    config: CameraConfig = field(default_factory=CameraConfig)
    target_layer_id: str | None = None

    @property
    def is_locked(self) -> bool:
        return self.config.default_is_locked

    def pan_to(self, coordinate: WorldCoordinate) -> None:
        if not self.is_locked:
            object.__setattr__(self, "position", coordinate)

    def pan_by(self, dx: PixelOffset, dy: PixelOffset) -> None:
        if not self.is_locked:
            new_pos = WorldCoordinate(x=self.position.x + dx, y=self.position.y + dy)
            object.__setattr__(self, "position", new_pos)

    def zoom_to(
        self, level: ZoomLevel, center: WorldCoordinate | None = None
    ) -> None:
        if self.is_locked:
            return
        old_zoom = self.zoom
        object.__setattr__(self, "zoom", level)
        if center is not None and old_zoom.multiplier > 0:
            scale_factor = level.multiplier / old_zoom.multiplier
            new_x = center.x - (center.x - self.position.x) * scale_factor
            new_y = center.y - (center.y - self.position.y) * scale_factor
            object.__setattr__(self, "position", WorldCoordinate(x=new_x, y=new_y))

    def zoom_in(
        self,
        center: WorldCoordinate | None = None,
        config: CameraConfig | None = None,
    ) -> None:
        cfg = config or CameraConfig()
        self.zoom_to(
            ZoomLevel(multiplier=self.zoom.multiplier * cfg.zoom_in_factor), center
        )

    def zoom_out(
        self,
        center: WorldCoordinate | None = None,
        config: CameraConfig | None = None,
    ) -> None:
        cfg = config or CameraConfig()
        self.zoom_to(
            ZoomLevel(multiplier=self.zoom.multiplier * cfg.zoom_out_factor), center
        )

    def fit_to_world(self, world_width: WorldDimension, world_height: WorldDimension) -> None:
        if self.is_locked:
            return
        zoom_x = self.viewport.width / world_width
        zoom_y = self.viewport.height / world_height
        new_zoom = ZoomLevel(multiplier=min(zoom_x, zoom_y))
        object.__setattr__(self, "zoom", new_zoom)
        new_x = (world_width - self.viewport.width / new_zoom.multiplier) / 2
        new_y = (world_height - self.viewport.height / new_zoom.multiplier) / 2
        object.__setattr__(self, "position", WorldCoordinate(x=new_x, y=new_y))

    def get_transform_matrix(self) -> list[list[float]]:
        """Get 3x3 camera transformation matrix (world to viewport)."""
        theta = self.rotation.radians
        cos_t, sin_t = math.cos(theta), math.sin(theta)
        zoom = self.zoom.multiplier
        vpw, vph = self.viewport.width, self.viewport.height
        px, py = self.position.x, self.position.y
        return [
            [cos_t * zoom, -sin_t * zoom, -px * zoom + vpw / 2],
            [sin_t * zoom, cos_t * zoom, -py * zoom + vph / 2],
            [0.0, 0.0, 1.0],
        ]

    def world_to_viewport(self, world_x: Coordinate, world_y: Coordinate) -> tuple[Coordinate, Coordinate]:
        matrix = self.get_transform_matrix()
        x = matrix[0][0] * world_x + matrix[0][1] * world_y + matrix[0][2]
        y = matrix[1][0] * world_x + matrix[1][1] * world_y + matrix[1][2]
        return (x, y)

    def viewport_to_world(self, vx: Coordinate, vy: Coordinate) -> tuple[Coordinate, Coordinate]:
        matrix = self.get_transform_matrix()
        det = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
        if abs(det) < 1e-10:
            return (0.0, 0.0)
        inv_00, inv_01 = matrix[1][1] / det, -matrix[0][1] / det
        inv_10, inv_11 = -matrix[1][0] / det, matrix[0][0] / det
        tx = -(inv_00 * matrix[0][2] + inv_01 * matrix[1][2])
        ty = -(inv_10 * matrix[0][2] + inv_11 * matrix[1][2])
        return (inv_00 * vx + inv_01 * vy + tx, inv_10 * vx + inv_11 * vy + ty)


__all__ = [
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
]

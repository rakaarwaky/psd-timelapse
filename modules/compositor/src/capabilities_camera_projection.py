"""Project every independent compositor plane through one perspective camera."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from modules.animator.src.utility_animator_silk_easing import silk_ease
from modules.compositor.src.contract_compositor_protocol import (
    ICameraProjectionProtocol,
)
from modules.compositor.src.taxonomy_compositor_cache_vo import (
    validate_positive_size,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
    DEFAULT_FOCAL_LENGTH,
    OUTPUT_SIZE_ERROR,
    SENSOR_HEIGHT_MM,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    DEFAULT_PLANE_CENTER,
    CameraState,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraMotion,
    CameraTimeline,
)
from modules.compositor.src.utility_camera_framing import (
    compute_frame_camera_state as _compute_cam,
)
from modules.compositor.src.utility_camera_framing import (
    world_anchor_for_output_point as _world_anchor,
)


# ─── Block 1: Module Declaration ───
@dataclass(frozen=True)
class CapabilitiesCameraProjection(ICameraProjectionProtocol):
    """Project every independent compositor plane through one perspective camera."""

    default_distance: float = DEFAULT_CAMERA_DISTANCE
    default_focal_length: float = DEFAULT_FOCAL_LENGTH

    # ─── Block 2: Module Contract ───
    def compute_frame_camera_state(
        self,
        manifest_layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        animator_layers: Mapping[str, object],
        frame_index: int,
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        scene_scale: float,
        camera_distance: float,
        *,
        timeline: CameraTimeline | None = None,
    ) -> CameraState:
        """Compute the dynamic tracking camera state for a frame.

        Forwards the scene-scoped ``timeline`` so per-frame sampling reuses
        the one validated parse of the manifest instead of rebuilding it.
        """
        return _compute_cam(
            manifest_layers,
            layer_images,
            animator_layers,
            frame_index,
            scene_size,
            scene_origin,
            scene_scale,
            camera_distance,
            ease=silk_ease,
            timeline=timeline,
        )

    def camera_state_from_motion(
        self,
        frame_index: int,
        motion: CameraMotion,
        output_size: tuple[int, int],
    ) -> CameraState:
        """Convert an interpolated pan/tilt/zoom pose into a perspective CameraState."""
        validate_positive_size(output_size, OUTPUT_SIZE_ERROR)
        pose = motion.sample(frame_index)
        target = Vector3(pose.pan_x, pose.pan_y, 0.0)
        distance = self.default_distance / pose.zoom
        pitch = math.radians(max(-89.0, min(89.0, pose.tilt_x_degrees)))
        yaw = math.radians(pose.tilt_y_degrees)
        horizontal_distance = distance * math.cos(pitch)
        offset = Vector3(
            horizontal_distance * math.sin(yaw),
            distance * math.sin(pitch),
            horizontal_distance * math.cos(yaw),
        )
        return CameraState(
            position=target.add(offset),
            target=target,
            up=Vector3(0.0, math.cos(pitch), math.sin(pitch)),
            focal_length=self.default_focal_length,
            near_clip=10.0,
            far_clip=max(distance * 20.0, 10000.0),
        )

    def world_anchor_for_output_point(
        self,
        output_size: tuple[int, int],
        output_point: tuple[float, float],
        camera: CameraState,
        plane_z: float,
    ) -> Vector3:
        """Intersect the camera ray through an output pixel with a world-Z plane."""
        return _world_anchor(output_size, output_point, camera, plane_z)

    def plane_scale_for_full_frame(
        self,
        output_size: tuple[int, int],
        camera: CameraState,
        plane_z: float,
        plane_center: Vector3 | None = None,
        margin: float = 1.02,
    ) -> float:
        """Return the scale for an output-sized plane to cover the full camera viewport."""
        width, height = self._validate_output_size(output_size)
        plane_center = self._resolve_plane_center(plane_center)
        self._validate_margin(margin)
        depth = self._validate_plane_depth(camera, plane_z)
        visible_height, visible_width = self._visible_viewport_size(
            camera, width, height, depth
        )
        offset_x = abs(plane_center.x - camera.position.x)
        offset_y = abs(plane_center.y - camera.position.y)
        required_height = visible_height + 2.0 * offset_y
        required_width = visible_width + 2.0 * offset_x
        return max(required_height / height, required_width / width) * margin

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return (
            f"CapabilitiesCameraProjection(default_distance={self.default_distance}, "
            f"default_focal_length={self.default_focal_length})"
        )

    @staticmethod
    def _visible_viewport_size(
        camera: CameraState,
        width: int,
        height: int,
        depth: float,
    ) -> tuple[float, float]:
        field_of_view = 2.0 * math.atan(SENSOR_HEIGHT_MM / (2.0 * camera.focal_length))
        visible_height = 2.0 * depth * math.tan(field_of_view / 2.0)
        visible_width = visible_height * width / height
        return visible_height, visible_width

    @staticmethod
    def _validate_output_size(output_size: tuple[int, int]) -> tuple[int, int]:
        validate_positive_size(output_size, OUTPUT_SIZE_ERROR)
        width, height = output_size
        return width, height

    @staticmethod
    def _resolve_plane_center(plane_center: Vector3 | None) -> Vector3:
        if plane_center is None:
            return DEFAULT_PLANE_CENTER
        return plane_center

    @staticmethod
    def _validate_margin(margin: float) -> None:
        if margin < 1.0:
            raise ValueError("Full-frame plane margin must be at least one")

    @staticmethod
    def _validate_plane_depth(camera: CameraState, plane_z: float) -> float:
        depth = camera.position.z - plane_z
        if depth <= 0.0:
            raise ValueError("Plane must be in front of the camera")
        return depth


__all__ = [
    "CapabilitiesCameraProjection",
]

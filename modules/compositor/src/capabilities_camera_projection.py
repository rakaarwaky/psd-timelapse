"""Project every independent compositor plane through one perspective camera."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import chain

from modules.compositor.src.utility_camera_framing import (
    compute_frame_camera_state as _compute_cam,
)
from modules.compositor.src.utility_camera_framing import (
    world_anchor_for_output_point as _world_anchor,
)
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
    OUTPUT_SIZE_ERROR,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraMotion,
    CameraState,
    CanvasMapping,
    SceneFrame,
    SceneLayer,
    Vector3,
    validate_positive_size,
)

_DEFAULT_PLANE_CENTER = Vector3()


# ─── Block 1: Class Definition & Constructor ──────────────
@dataclass(frozen=True)
class CapabilitiesCameraProjection(CameraProjectionProtocol):
    """Project every independent compositor plane through one perspective camera."""

    default_distance: float = DEFAULT_CAMERA_DISTANCE
    default_focal_length: float = 52.0

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def camera_state(
        self,
        frame_index: int,
        action_state: Mapping[str, object],
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return deterministic camera state driven by the active action state."""
        if frame_index < 0:
            raise ValueError("Frame index must not be negative")
        validate_positive_size(output_size, OUTPUT_SIZE_ERROR)
        target_x, target_y = self._camera_target(action_state)
        zoom = max(self._camera_zoom(action_state), 0.1)
        distance = self.default_distance / zoom
        focal_length = max(self._camera_focal_length(action_state), 1.0)
        return CameraState(
            position=Vector3(target_x, target_y, distance),
            target=Vector3(target_x, target_y, 0.0),
            focal_length=focal_length,
            near_clip=10.0,
            far_clip=max(distance * 20.0, 10000.0),
        )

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
    ) -> CameraState:
        """Compute the dynamic tracking camera state for a frame."""
        return _compute_cam(
            manifest_layers,
            layer_images,
            animator_layers,
            frame_index,
            scene_size,
            scene_origin,
            scene_scale,
            camera_distance,
        )

    def camera_state_from_motion(
        self,
        frame_index: int,
        motion: CameraMotion,
        output_size: tuple[int, int],
    ) -> CameraState:
        """Convert an interpolated pan/tilt/zoom pose into a perspective CameraState."""
        # Step 5: Validate the output dimensions.
        validate_positive_size(output_size, OUTPUT_SIZE_ERROR)
        # Step 6: Sample the interpolated pose and derive its orbit distance.
        pose = motion.sample(frame_index)
        target = Vector3(pose.pan_x, pose.pan_y, 0.0)
        distance = self.default_distance / pose.zoom
        # Step 7: Convert tilt degrees into bounded pitch/yaw orientation.
        pitch = math.radians(max(-89.0, min(89.0, pose.tilt_x_degrees)))
        yaw = math.radians(pose.tilt_y_degrees)
        horizontal_distance = distance * math.cos(pitch)
        offset = Vector3(
            horizontal_distance * math.sin(yaw),
            distance * math.sin(pitch),
            horizontal_distance * math.cos(yaw),
        )
        # Step 8: Orbit the camera around the target and assemble its state.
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

    def project_frame(
        self,
        mapping: CanvasMapping,
        photoshop_ui: object,
        interaction_ui: object,
        design_mockup: Sequence[object],
        frame_index: int,
        output_size: tuple[int, int],
        action_state: Mapping[str, object],
    ) -> SceneFrame:
        """Assemble all visible planes into one immutable projected SceneFrame."""
        # Step 17: Collect projected layers from every capability plane.
        layers = tuple(
            chain(
                self._extract_layers(design_mockup),
                self._extract_layers(photoshop_ui),
                self._extract_layers(interaction_ui),
            )
        )
        # Step 18: Resolve the deterministic camera state for this frame.
        camera = self.camera_state(frame_index, action_state, output_size)
        # Step 19: Assemble the immutable projected scene frame.
        return SceneFrame(
            layers=layers,
            camera=camera,
            output_size=output_size,
            frame_index=frame_index,
            clip_bounds=None,
        )

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return (
            f"CapabilitiesCameraProjection(default_distance={self.default_distance}, "
            f"default_focal_length={self.default_focal_length})"
        )

    @staticmethod
    def _camera_target(action_state: Mapping[str, object]) -> tuple[float, float]:
        raw_target_x = action_state.get("camera_target_x", 0.0)
        raw_target_y = action_state.get("camera_target_y", 0.0)
        x = float(raw_target_x) if isinstance(raw_target_x, (int, float)) else 0.0
        y = float(raw_target_y) if isinstance(raw_target_y, (int, float)) else 0.0
        return x, y

    @staticmethod
    def _camera_zoom(action_state: Mapping[str, object]) -> float:
        raw_zoom = action_state.get("camera_zoom", 1.0)
        return float(raw_zoom) if isinstance(raw_zoom, (int, float)) else 1.0

    @staticmethod
    def _camera_focal_length(
        action_state: Mapping[str, object],
        default_focal_length: float = 52.0,
    ) -> float:
        raw_focal_length = action_state.get(
            "camera_focal_length", default_focal_length
        )
        return (
            float(raw_focal_length)
            if isinstance(raw_focal_length, (int, float))
            else default_focal_length
        )

    @staticmethod
    def _build_camera_basis(
        camera: CameraState,
    ) -> tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]:
        forward = CapabilitiesCameraProjection._unit_vector(
            camera.target.x - camera.position.x,
            camera.target.y - camera.position.y,
            camera.target.z - camera.position.z,
        )
        right = CapabilitiesCameraProjection._unit_vector(
            forward[1] * camera.up.z - forward[2] * camera.up.y,
            forward[2] * camera.up.x - forward[0] * camera.up.z,
            forward[0] * camera.up.y - forward[1] * camera.up.x,
        )
        corrected_up = (
            right[1] * forward[2] - right[2] * forward[1],
            right[2] * forward[0] - right[0] * forward[2],
            right[0] * forward[1] - right[1] * forward[0],
        )
        return forward, right, corrected_up

    @staticmethod
    def _ray_direction(
        forward: tuple[float, float, float],
        right: tuple[float, float, float],
        corrected_up: tuple[float, float, float],
        focal_length: float,
        width: int,
        height: int,
        output_point: tuple[float, float],
    ) -> tuple[float, float, float]:
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * focal_length))
        aspect = width / height
        ndc_x = 2.0 * output_point[0] / width - 1.0
        ndc_y = 1.0 - 2.0 * output_point[1] / height
        horizontal = ndc_x * math.tan(field_of_view / 2.0) * aspect
        vertical = ndc_y * math.tan(field_of_view / 2.0)
        return CapabilitiesCameraProjection._unit_vector(
            forward[0] + right[0] * horizontal + corrected_up[0] * vertical,
            forward[1] + right[1] * horizontal + corrected_up[1] * vertical,
            forward[2] + right[2] * horizontal + corrected_up[2] * vertical,
        )

    @staticmethod
    def _visible_viewport_size(
        camera: CameraState,
        width: int,
        height: int,
        depth: float,
    ) -> tuple[float, float]:
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * camera.focal_length))
        visible_height = 2.0 * depth * math.tan(field_of_view / 2.0)
        visible_width = visible_height * width / height
        return visible_height, visible_width

    @staticmethod
    def _unit_vector(x: float, y: float, z: float) -> tuple[float, float, float]:
        length = math.sqrt(x * x + y * y + z * z)
        if length <= 1e-12:
            raise ValueError("Camera basis vector must not have zero length")
        return x / length, y / length, z / length

    @staticmethod
    def _extract_layers(value: object) -> list[SceneLayer]:
        """Normalize a capability result into immutable design mockup planes."""
        layers = CapabilitiesCameraProjection._coerce_to_layer_sequence(value)
        if not layers:
            return []
        if not all(isinstance(layer, SceneLayer) for layer in layers):
            raise TypeError(
                "Camera Projection inputs must contain projected plane values"
            )
        return layers

    @staticmethod
    def _coerce_to_layer_sequence(value: object) -> list[SceneLayer]:
        if isinstance(value, SceneLayer):
            return [value]
        if isinstance(value, Sequence) and not isinstance(
            value, (str, bytes, bytearray)
        ):
            return list(value)
        candidate = getattr(value, "layers", ())
        if isinstance(candidate, Sequence):
            return list(candidate)
        return []

    @staticmethod
    def _validate_output_size(output_size: tuple[int, int]) -> tuple[int, int]:
        validate_positive_size(output_size, OUTPUT_SIZE_ERROR)
        width, height = output_size
        return width, height

    @staticmethod
    def _validate_output_point(output_point: tuple[float, float]) -> None:
        if not all(math.isfinite(value) for value in output_point):
            raise ValueError("Output point must be finite")

    @staticmethod
    def _validate_ray_direction(direction: tuple[float, float, float]) -> None:
        if abs(direction[2]) <= 1e-9:
            raise ValueError("Camera ray is parallel to the requested plane")

    @staticmethod
    def _validate_plane_distance(distance: float) -> None:
        if distance <= 0.0:
            raise ValueError("Requested plane must be in front of the camera")

    @staticmethod
    def _resolve_plane_center(plane_center: Vector3 | None) -> Vector3:
        if plane_center is None:
            return _DEFAULT_PLANE_CENTER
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

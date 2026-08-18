from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import math

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    Vector3,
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

    keyframes: tuple[CameraKeyframe, ...]

    def __post_init__(self) -> None:
        if not self.keyframes:
            raise ValueError("Camera motion requires at least one keyframe")
        frame_indices = tuple(keyframe.frame_index for keyframe in self.keyframes)
        if frame_indices != tuple(sorted(frame_indices)):
            raise ValueError("Camera keyframes must be sorted by frame index")
        if len(set(frame_indices)) != len(frame_indices):
            raise ValueError("Camera keyframe frame indices must be unique")

    def sample(self, frame_index: int) -> CameraKeyframe:
        """Sample the motion, clamping outside the first and last keyframes."""
        if frame_index < 0:
            raise ValueError("Camera sample frame index must not be negative")
        if frame_index <= self.keyframes[0].frame_index:
            return self.keyframes[0]
        if frame_index >= self.keyframes[-1].frame_index:
            return self.keyframes[-1]
        for left, right in zip(self.keyframes, self.keyframes[1:]):
            if left.frame_index <= frame_index <= right.frame_index:
                span = right.frame_index - left.frame_index
                progress = (frame_index - left.frame_index) / span
                return CameraKeyframe(
                    frame_index=frame_index,
                    pan_x=_lerp(left.pan_x, right.pan_x, progress),
                    pan_y=_lerp(left.pan_y, right.pan_y, progress),
                    tilt_x_degrees=_lerp(left.tilt_x_degrees, right.tilt_x_degrees, progress),
                    tilt_y_degrees=_lerp(left.tilt_y_degrees, right.tilt_y_degrees, progress),
                    zoom=_lerp(left.zoom, right.zoom, progress),
                )
        raise RuntimeError("Camera motion keyframe interval could not be resolved")


def _unit_vector(x: float, y: float, z: float) -> tuple[float, float, float]:
    length = math.sqrt(x * x + y * y + z * z)
    if length <= 1e-12:
        raise ValueError("Camera basis vector must not have zero length")
    return x / length, y / length, z / length


def _lerp(start: float, end: float, progress: float) -> float:
    """Linearly interpolate one scalar value."""
    return start + (end - start) * progress


@dataclass(frozen=True)
class CameraProjectionCapability:
    """Project every independent compositor plane through one perspective camera."""

    default_distance: float = 1800.0
    default_focal_length: float = 52.0

    def camera_state(
        self,
        frame_index: int,
        action_state: Mapping[str, object],
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return deterministic camera state driven by the active action state."""
        if frame_index < 0:
            raise ValueError("Frame index must not be negative")
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError("Output size must be positive")
        target_x = float(action_state.get("camera_target_x", 0.0))
        target_y = float(action_state.get("camera_target_y", 0.0))
        zoom = max(float(action_state.get("camera_zoom", 1.0)), 0.1)
        distance = self.default_distance / zoom
        focal_length = max(float(action_state.get("camera_focal_length", self.default_focal_length)), 1.0)
        return CameraState(
            position=Vector3(target_x, target_y, distance),
            target=Vector3(target_x, target_y, 0.0),
            focal_length=focal_length,
            near_clip=0.1,
            far_clip=max(distance * 20.0, 10000.0),
        )

    def camera_state_from_motion(
        self,
        frame_index: int,
        motion: CameraMotion,
        output_size: tuple[int, int],
    ) -> CameraState:
        """Convert an interpolated pan/tilt/zoom pose into a perspective CameraState."""
        if output_size[0] <= 0 or output_size[1] <= 0:
            raise ValueError("Output size must be positive")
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
            near_clip=0.1,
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
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError("Output size must be positive")
        if not all(math.isfinite(value) for value in output_point):
            raise ValueError("Output point must be finite")
        forward = _unit_vector(
            camera.target.x - camera.position.x,
            camera.target.y - camera.position.y,
            camera.target.z - camera.position.z,
        )
        right = _unit_vector(
            forward[1] * camera.up.z - forward[2] * camera.up.y,
            forward[2] * camera.up.x - forward[0] * camera.up.z,
            forward[0] * camera.up.y - forward[1] * camera.up.x,
        )
        corrected_up = (
            right[1] * forward[2] - right[2] * forward[1],
            right[2] * forward[0] - right[0] * forward[2],
            right[0] * forward[1] - right[1] * forward[0],
        )
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * camera.focal_length))
        aspect = width / height
        ndc_x = 2.0 * output_point[0] / width - 1.0
        ndc_y = 1.0 - 2.0 * output_point[1] / height
        horizontal = ndc_x * math.tan(field_of_view / 2.0) * aspect
        vertical = ndc_y * math.tan(field_of_view / 2.0)
        direction = _unit_vector(
            forward[0] + right[0] * horizontal + corrected_up[0] * vertical,
            forward[1] + right[1] * horizontal + corrected_up[1] * vertical,
            forward[2] + right[2] * horizontal + corrected_up[2] * vertical,
        )
        if abs(direction[2]) <= 1e-9:
            raise ValueError("Camera ray is parallel to the requested plane")
        distance = (plane_z - camera.position.z) / direction[2]
        if distance <= 0.0:
            raise ValueError("Requested plane must be in front of the camera")
        return Vector3(
            camera.position.x + direction[0] * distance,
            camera.position.y + direction[1] * distance,
            plane_z,
        )

    def scene_scale_for_safe_zone(
        self,
        pixels_per_scene: float,
        ui_scale: float,
        camera: CameraState,
        reference_plane_z: float = 31.0,
    ) -> float:
        """Map native scene units to the Photoshop safe-zone plane at camera depth."""
        if pixels_per_scene <= 0.0:
            raise ValueError("Safe-zone pixels-per-scene must be positive")
        if ui_scale <= 0.0:
            raise ValueError("UI scale must be positive")
        depth = camera.position.z - reference_plane_z
        if depth <= 0.0:
            raise ValueError("Reference plane must be in front of the camera")
        return pixels_per_scene * ui_scale * camera.position.z / depth

    def plane_scale_for_full_frame(
        self,
        output_size: tuple[int, int],
        camera: CameraState,
        plane_z: float,
        plane_center: Vector3 = Vector3(),
        margin: float = 1.02,
    ) -> float:
        """Return the scale for an output-sized plane to cover the full camera viewport.

        UI, canvas, and interaction textures are output-sized planes. Their scale
        must be derived from the perspective frustum at their own Z depth; fitting
        them to the extracted PSD scene size leaves a visible matte around the frame.
        """
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError("Output size must be positive")
        if margin < 1.0:
            raise ValueError("Full-frame plane margin must be at least one")
        depth = camera.position.z - plane_z
        if depth <= 0.0:
            raise ValueError("Plane must be in front of the camera")
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * camera.focal_length))
        visible_height = 2.0 * depth * math.tan(field_of_view / 2.0)
        visible_width = visible_height * width / height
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
        layers = (
            self._extract_layers(design_mockup)
            + self._extract_layers(photoshop_ui)
            + self._extract_layers(interaction_ui)
        )
        camera = self.camera_state(frame_index, action_state, output_size)
        return SceneFrame(
            layers=layers,
            camera=camera,
            output_size=output_size,
            frame_index=frame_index,
            clip_bounds=mapping.clip_bounds_world(),
        )

    @staticmethod
    def _extract_layers(value: object) -> tuple[SceneLayer, ...]:
        """Normalize a capability result into immutable design mockup planes."""
        if isinstance(value, SceneLayer):
            return (value,)
        if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            layers = tuple(value)
        else:
            candidate = getattr(value, "layers", ())
            if not isinstance(candidate, Sequence):
                return ()
            layers = tuple(candidate)
        if not all(isinstance(layer, SceneLayer) for layer in layers):
            raise TypeError("Camera Projection inputs must contain projected plane values")
        return layers


__all__ = [
    "CameraKeyframe",
    "CameraMotion",
    "CameraProjectionCapability",
]

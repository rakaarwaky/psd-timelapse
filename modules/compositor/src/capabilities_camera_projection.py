"""Project every independent compositor plane through one perspective camera."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import chain

from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraMotion,
    CameraState,
    CanvasMapping,
    SceneFrame,
    SceneLayer,
    Vector3,
)

_DEFAULT_PLANE_CENTER = Vector3()
_OUTPUT_SIZE_ERROR = "Output size must be positive"


@dataclass(frozen=True)
class CapabilitiesCameraProjection(CameraProjectionProtocol):
    """Project every independent compositor plane through one perspective camera."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    default_distance: float = 1800.0
    default_focal_length: float = 52.0

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def camera_state(
        self,
        frame_index: int,
        action_state: Mapping[str, object],
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return deterministic camera state driven by the active action state."""
        # Step 1: Reject negative frames and non-positive output sizes.
        if frame_index < 0:
            raise ValueError("Frame index must not be negative")
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError(_OUTPUT_SIZE_ERROR)
        # Step 2: Read and normalize pan targets and zoom from action state.
        raw_target_x = action_state.get("camera_target_x", 0.0)
        raw_target_y = action_state.get("camera_target_y", 0.0)
        raw_zoom = action_state.get("camera_zoom", 1.0)
        target_x = float(raw_target_x) if isinstance(raw_target_x, (int, float)) else 0.0
        target_y = float(raw_target_y) if isinstance(raw_target_y, (int, float)) else 0.0
        zoom = max(float(raw_zoom) if isinstance(raw_zoom, (int, float)) else 1.0, 0.1)
        # Step 3: Derive camera distance and focal length from zoom.
        distance = self.default_distance / zoom
        raw_focal_length = action_state.get(
            "camera_focal_length", self.default_focal_length
        )
        focal_length = max(
            float(raw_focal_length)
            if isinstance(raw_focal_length, (int, float))
            else self.default_focal_length,
            1.0,
        )
        # Step 4: Assemble the deterministic camera state.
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
        # Step 5: Validate the output dimensions.
        if output_size[0] <= 0 or output_size[1] <= 0:
            raise ValueError(_OUTPUT_SIZE_ERROR)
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
        # Step 9: Validate output size and output point coordinates.
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError(_OUTPUT_SIZE_ERROR)
        if not all(math.isfinite(value) for value in output_point):
            raise ValueError("Output point must be finite")
        # Step 10: Build the orthonormal camera basis vectors.
        forward = self._unit_vector(
            camera.target.x - camera.position.x,
            camera.target.y - camera.position.y,
            camera.target.z - camera.position.z,
        )
        right = self._unit_vector(
            forward[1] * camera.up.z - forward[2] * camera.up.y,
            forward[2] * camera.up.x - forward[0] * camera.up.z,
            forward[0] * camera.up.y - forward[1] * camera.up.x,
        )
        corrected_up = (
            right[1] * forward[2] - right[2] * forward[1],
            right[2] * forward[0] - right[0] * forward[2],
            right[0] * forward[1] - right[1] * forward[0],
        )
        # Step 11: Convert the output pixel into a camera-space ray direction.
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * camera.focal_length))
        aspect = width / height
        ndc_x = 2.0 * output_point[0] / width - 1.0
        ndc_y = 1.0 - 2.0 * output_point[1] / height
        horizontal = ndc_x * math.tan(field_of_view / 2.0) * aspect
        vertical = ndc_y * math.tan(field_of_view / 2.0)
        direction = self._unit_vector(
            forward[0] + right[0] * horizontal + corrected_up[0] * vertical,
            forward[1] + right[1] * horizontal + corrected_up[1] * vertical,
            forward[2] + right[2] * horizontal + corrected_up[2] * vertical,
        )
        # Step 12: Intersect the ray with the requested world-Z plane.
        if abs(direction[2]) <= 1e-9:
            raise ValueError("Camera ray is parallel to the requested plane")
        distance = (plane_z - camera.position.z) / direction[2]
        if distance <= 0.0:
            raise ValueError("Requested plane must be in front of the camera")
        # Step 13: Return the world anchor point on the plane.
        return Vector3(
            camera.position.x + direction[0] * distance,
            camera.position.y + direction[1] * distance,
            plane_z,
        )

    def plane_scale_for_full_frame(
        self,
        output_size: tuple[int, int],
        camera: CameraState,
        plane_z: float,
        plane_center: Vector3 | None = None,
        margin: float = 1.02,
    ) -> float:
        """Return the scale for an output-sized plane to cover the full camera viewport."""
        # Step 14: Validate size, margin, and plane depth.
        width, height = output_size
        if width <= 0 or height <= 0:
            raise ValueError(_OUTPUT_SIZE_ERROR)
        if plane_center is None:
            plane_center = _DEFAULT_PLANE_CENTER
        if margin < 1.0:
            raise ValueError("Full-frame plane margin must be at least one")
        depth = camera.position.z - plane_z
        if depth <= 0.0:
            raise ValueError("Plane must be in front of the camera")
        # Step 15: Measure the visible viewport extents at the plane depth.
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * camera.focal_length))
        visible_height = 2.0 * depth * math.tan(field_of_view / 2.0)
        visible_width = visible_height * width / height
        # Step 16: Expand coverage by plane-center offsets and safety margin.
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
            clip_bounds=mapping.clip_bounds_world(),
        )

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return f"CapabilitiesCameraProjection(default_distance={self.default_distance}, default_focal_length={self.default_focal_length})"

    @staticmethod
    def _unit_vector(x: float, y: float, z: float) -> tuple[float, float, float]:
        length = math.sqrt(x * x + y * y + z * z)
        if length <= 1e-12:
            raise ValueError("Camera basis vector must not have zero length")
        return x / length, y / length, z / length

    @staticmethod
    def _extract_layers(value: object) -> list[SceneLayer]:
        """Normalize a capability result into immutable design mockup planes."""
        if isinstance(value, SceneLayer):
            return [value]
        if isinstance(value, Sequence) and not isinstance(
            value, (str, bytes, bytearray)
        ):
            layers = tuple(value)
        else:
            candidate = getattr(value, "layers", ())
            if not isinstance(candidate, Sequence):
                return []
            layers = tuple(candidate)
        if not all(isinstance(layer, SceneLayer) for layer in layers):
            raise TypeError(
                "Camera Projection inputs must contain projected plane values"
            )
        return list(layers)


__all__ = [
    "CameraMotion",
    "CapabilitiesCameraProjection",
]

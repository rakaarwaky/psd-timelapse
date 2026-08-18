from collections.abc import Mapping, Sequence
from typing import Protocol

from modules.compositor.src.capabilities_camera_projection import CameraMotion
from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    CameraState,
    SceneFrame,
    Vector3,
)


class CameraProjectionProtocol(Protocol):
    def camera_state_from_motion(
        self,
        frame_index: int,
        motion: CameraMotion,
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return a perspective camera state sampled from pan/tilt/zoom keyframes."""

    def world_anchor_for_output_point(
        self,
        output_size: tuple[int, int],
        output_point: tuple[float, float],
        camera: CameraState,
        plane_z: float,
    ) -> Vector3:
        """Return the world point at a layer depth under an output pixel anchor."""

    def scene_scale_for_safe_zone(
        self,
        pixels_per_scene: float,
        ui_scale: float,
        camera: CameraState,
        reference_plane_z: float = 31.0,
    ) -> float:
        """Return the native-scene scale that matches the Photoshop safe-zone plane."""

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
        """Assemble and project all visible planes through one camera."""

    def camera_state(
        self,
        frame_index: int,
        action_state: Mapping[str, object],
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return a deterministic perspective camera state for one frame."""

"""Camera projection protocol for compositor."""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraMotion,
    CameraState,
    CanvasMapping,
    SceneFrame,
    Vector3,
)


class CameraProjectionProtocol(ABC):
    """Camera projection protocol for compositor."""
    @abstractmethod
    def camera_state_from_motion(
        self,
        frame_index: int,
        motion: CameraMotion,
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return a perspective camera state sampled from pan/tilt/zoom keyframes."""

    @abstractmethod
    def world_anchor_for_output_point(
        self,
        output_size: tuple[int, int],
        output_point: tuple[float, float],
        camera: CameraState,
        plane_z: float,
    ) -> Vector3:
        """Return the world point at a layer depth under an output pixel anchor."""

    @abstractmethod
    def plane_scale_for_full_frame(
        self,
        output_size: tuple[int, int],
        camera: CameraState,
        plane_z: float,
        plane_center: Vector3 | None = None,
        margin: float = 1.02,
    ) -> float:
        """Return the scale needed for an output-sized plane to cover the viewport."""

    @abstractmethod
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

    @abstractmethod
    def camera_state(
        self,
        frame_index: int,
        action_state: Mapping[str, object],
        output_size: tuple[int, int],
    ) -> CameraState:
        """Return a camera state constructed directly from action state."""

    @abstractmethod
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


__all__ = ["CameraProjectionProtocol"]

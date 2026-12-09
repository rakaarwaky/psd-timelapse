"""Camera projection protocol for compositor."""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from modules.shared.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Vector3,
)
from modules.shared.src.taxonomy_compositor_vo import (
    CameraTimeline,
)

from modules.shared.src.taxonomy_compositor_vo import (
    CameraMotion,
    CameraTimeline,
)


class ICameraProjectionProtocol(ABC):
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

        ``timeline`` is the scene-scoped animated-layer timeline built once
        per scene and reused across frame samples; omitting it builds the
        timeline for the single call (one-shot/debug callers).
        """


__all__ = ["ICameraProjectionProtocol"]

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    Vector3,
)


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


__all__ = ["CameraProjectionCapability"]

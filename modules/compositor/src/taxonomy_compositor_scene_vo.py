"""3D scene and camera value objects for the compositor domain."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from modules.compositor.src.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
    DEFAULT_FOCAL_LENGTH,
)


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
    ui_composite: tuple[object, tuple[int, int]] | None = None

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

    @classmethod
    def canonical(
        cls,
        distance: float = DEFAULT_CAMERA_DISTANCE,
        focal_length: float = DEFAULT_FOCAL_LENGTH,
        far_clip: float = 10000.0,
    ) -> CameraState:
        """Return a neutral front-facing camera centered on the origin."""
        return cls(
            position=Vector3(0.0, 0.0, distance),
            target=Vector3(0.0, 0.0, 0.0),
            focal_length=focal_length,
            far_clip=far_clip,
        )


@dataclass(frozen=True)
class SceneFrame:
    """All independent layers needed to render a single frame."""

    layers: tuple[SceneLayer, ...]
    camera: CameraState
    output_size: tuple[int, int]
    frame_index: int

    def __post_init__(self) -> None:
        if self.output_size[0] <= 0 or self.output_size[1] <= 0:
            raise ValueError("Scene frame output size must be positive")
        if self.frame_index < 0:
            raise ValueError("Scene frame index must not be negative")


__all__ = [
    "DEFAULT_PLANE_CENTER",
    "CameraState",
    "Rotation3",
    "Scale3",
    "SceneFrame",
    "SceneLayer",
    "SceneLayerKind",
    "SceneTransform",
    "Vector3",
]

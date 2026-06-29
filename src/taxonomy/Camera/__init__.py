"""Goal: Camera domain exports."""

from __future__ import annotations

from .Camera_vo import (
    WorldCoordinate,
    ViewportCoordinate,
    Vector2D,
    RotationAngle,
    ZoomLevel,
    PixelDimension,
    Resolution,
    ViewportDimensions,
    Distance,
    CameraConfig,
)
from .Camera_entity import (
    CameraSequence,
    CameraAction,
    CameraEntity,
)
from .Camera_event import (
    CameraMovedEvent,
    ZoomChangedEvent,
    ViewportUpdatedEvent,
    CameraPathComputedEvent,
    CameraFailedEvent,
)

__all__ = [
    # Value Objects
    "WorldCoordinate",
    "ViewportCoordinate",
    "Vector2D",
    "RotationAngle",
    "ZoomLevel",
    "PixelDimension",
    "Resolution",
    "ViewportDimensions",
    "Distance",
    "CameraConfig",
    # Entities
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
    # Events
    "CameraMovedEvent",
    "ZoomChangedEvent",
    "ViewportUpdatedEvent",
    "CameraPathComputedEvent",
    "CameraFailedEvent",
]

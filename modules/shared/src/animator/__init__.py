"""
Module: shared.animator

Purpose:
    Shared types for the animator feature (brush, drag, animation, camera entities/events).
"""

from .taxonomy_animator_vo import (
    BrushSize,
    BrushPressure,
    BrushOpacity,
    DragSpeed,
    DragDistance,
    DragOffset,
)
from .taxonomy_animator_entity import (
    RevealMaskEntity,
    BrushEntity,
    DragEntity,
)
from .taxonomy_animator_event import (
    AnimationStartedEvent,
    BrushStrokeAnimatedEvent,
    DragAnimatedEvent,
    KeyframeInterpolatedEvent,
    AnimationCompletedEvent,
    AnimationFailedEvent,
)
from .taxonomy_animator_camera_vo import (
    WorldCoordinate,
    RotationAngle,
    ZoomLevel,
    ViewportDimensions,
    CameraConfig,
)
from .taxonomy_animator_camera_entity import (
    CameraSequence,
    CameraAction,
    CameraEntity,
)
from .taxonomy_animator_camera_event import (
    CameraMovedEvent,
    ZoomChangedEvent,
    ViewportUpdatedEvent,
    CameraPathComputedEvent,
    CameraFailedEvent,
)
from .taxonomy_animator_error import *
from .contract_animator_protocol import *
from .contract_animate_brush_protocol import *
from .contract_animate_drag_protocol import *
from .contract_generate_drag_path_protocol import *
from .contract_animator_port_protocol import *

__all__ = [
    # Value Objects
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
    # Entities
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
    # Events
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
    # Camera VOs
    "WorldCoordinate",
    "RotationAngle",
    "ZoomLevel",
    "ViewportDimensions",
    "CameraConfig",
    # Camera Entities
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
    # Camera Events
    "CameraMovedEvent",
    "ZoomChangedEvent",
    "ViewportUpdatedEvent",
    "CameraPathComputedEvent",
    "CameraFailedEvent",
]

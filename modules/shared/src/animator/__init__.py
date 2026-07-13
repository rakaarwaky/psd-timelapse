"""
Module: shared.animator

Purpose:
    Shared types for the animator feature (brush, drag, animation, camera entities/events).
"""

from .taxonomy_animator_vo import BrushSize, BrushPressure, BrushOpacity, DragSpeed, DragDistance, DragOffset
from .taxonomy_animator_entity import RevealMaskEntity, BrushEntity, DragEntity
from .taxonomy_animator_event import AnimationStartedEvent, BrushStrokeAnimatedEvent, DragAnimatedEvent, KeyframeInterpolatedEvent, AnimationCompletedEvent, AnimationFailedEvent
from .taxonomy_animator_camera_vo import WorldCoordinate, RotationAngle, ZoomLevel, ViewportDimensions, CameraConfig
from .taxonomy_animator_camera_entity import CameraSequence, CameraAction, CameraEntity
from .taxonomy_animator_camera_event import CameraMovedEvent, ZoomChangedEvent, ViewportUpdatedEvent, CameraPathComputedEvent, CameraFailedEvent
from .taxonomy_animator_error import AnimationErrorCategory, TimelineEmptyError, InvalidKeyframeError, AnimationLayerNotFoundError, BezierPathFailedError, BrushRevealFailedError
from .contract_animator_protocol import Animator
from .contract_animate_brush_protocol import AnimateBrushProtocol
from .contract_animate_drag_port import AnimateDragProtocol
from .contract_generate_drag_path_port import GenerateDragPathProtocol
from .contract_animator_state_protocol import AnimatorProtocol
from .taxonomy_animator_manifest_vo import (
    MotionKeyframeVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
)
from .contract_animator_manifest_reader_port import AnimatorManifestReaderPort
from .contract_animator_manifest_writer_port import AnimatorManifestWriterPort

__all__ = [
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
    "WorldCoordinate",
    "RotationAngle",
    "ZoomLevel",
    "ViewportDimensions",
    "CameraConfig",
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
    "CameraMovedEvent",
    "ZoomChangedEvent",
    "ViewportUpdatedEvent",
    "CameraPathComputedEvent",
    "CameraFailedEvent",
    "AnimationErrorCategory",
    "TimelineEmptyError",
    "InvalidKeyframeError",
    "AnimationLayerNotFoundError",
    "BezierPathFailedError",
    "BrushRevealFailedError",
    "Animator",
    "AnimateBrushProtocol",
    "AnimateDragProtocol",
    "GenerateDragPathProtocol",
    "AnimatorProtocol",
    "MotionKeyframeVO",
    "BrushKeyframeVO",
    "DragKeyframeVO",
    "AnimatorLayerManifestVO",
    "AnimatorManifestVO",
    "AnimatorManifestReaderPort",
    "AnimatorManifestWriterPort",
]


"""
Module: shared.animator

Purpose:
    Shared types for the animator feature (brush, drag, animation, camera entities/events).
"""

from .taxonomy_animator_vo import BrushSize, BrushPressure, BrushOpacity, DragSpeed, DragDistance, DragOffset
from .taxonomy_animator_entity import RevealMaskEntity, BrushEntity, DragEntity
from .taxonomy_animator_camera_vo import WorldCoordinate, RotationAngle, ZoomLevel, ViewportDimensions, CameraConfig
from .taxonomy_animator_camera_entity import CameraSequence, CameraAction, CameraEntity
from .contract_animate_brush_protocol import AnimateBrushProtocol
from .contract_animator_state_protocol import AnimatorProtocol
from .taxonomy_animator_manifest_vo import (
    MotionKeyframeVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
)
from .contract_animator_manifest_reader_protocol import AnimatorManifestReaderPort
from .contract_animator_manifest_writer_protocol import AnimatorManifestWriterPort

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
    "WorldCoordinate",
    "RotationAngle",
    "ZoomLevel",
    "ViewportDimensions",
    "CameraConfig",
    "CameraSequence",
    "CameraAction",
    "CameraEntity",
    "AnimateBrushProtocol",
    "AnimatorProtocol",
    "MotionKeyframeVO",
    "BrushKeyframeVO",
    "DragKeyframeVO",
    "AnimatorLayerManifestVO",
    "AnimatorManifestVO",
    "AnimatorManifestReaderPort",
    "AnimatorManifestWriterPort",
]


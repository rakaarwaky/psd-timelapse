"""
Module: shared.animator

Purpose:
    Shared types for the animator feature (brush, drag, animation, camera entities/events).
"""

from .contract_manifest_writer_protocol import ManifestWriterProtocol
from .taxonomy_animator_vo import (
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
    BrushKeyframeVO,
    BrushOpacity,
    BrushPressure,
    BrushSize,
    DragDistance,
    DragKeyframeVO,
    DragOffset,
    DragSpeed,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)

__all__ = [
    "AnimatorLayerManifestVO",
    "AnimatorManifestVO",
    "BrushKeyframeVO",
    "BrushOpacity",
    "BrushPressure",
    "BrushSize",
    "DragDistance",
    "DragKeyframeVO",
    "DragOffset",
    "DragSpeed",
    "FrameRangeVO",
    "ManifestWriterProtocol",
    "MotionKeyframeVO",
    "SourceDirectionVO",
]

"""
Module: shared.animator

Purpose:
    Shared types for the animator feature (brush, drag, animation, camera entities/events).
"""

from .taxonomy_animator_vo import BrushSize, BrushPressure, BrushOpacity, DragSpeed, DragDistance, DragOffset
from .taxonomy_animator_vo import (
    MotionKeyframeVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
)
from .contract_manifest_writer_protocol import ManifestWriterProtocol

__all__ = [
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
    "MotionKeyframeVO",
    "BrushKeyframeVO",
    "DragKeyframeVO",
    "AnimatorLayerManifestVO",
    "AnimatorManifestVO",
    "ManifestWriterProtocol",
]

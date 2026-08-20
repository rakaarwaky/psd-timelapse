"""Shared taxonomy and contracts for the Animator feature."""

from .contract_animate_brush_protocol import AnimateBrushProtocol
from .contract_animator_aggregate import AnimatorAggregate
from .contract_drag_path_protocol import DragPathGeneratorProtocol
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
    "AnimateBrushProtocol",
    "AnimatorAggregate",
    "AnimatorLayerManifestVO",
    "AnimatorManifestVO",
    "BrushKeyframeVO",
    "BrushOpacity",
    "BrushPressure",
    "BrushSize",
    "DragDistance",
    "DragKeyframeVO",
    "DragOffset",
    "DragPathGeneratorProtocol",
    "DragSpeed",
    "FrameRangeVO",
    "ManifestWriterProtocol",
    "MotionKeyframeVO",
    "SourceDirectionVO",
]

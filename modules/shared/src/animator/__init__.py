"""Shared taxonomy and contracts for the Animator feature."""

from .contract_animate_brush_protocol import IAnimateBrushProtocol
from .contract_animator_aggregate import AnimatorAggregate
from .contract_drag_path_protocol import IDragPathGeneratorProtocol
from .contract_manifest_writer_protocol import (
    AnimatorIManifestWriterProtocol,
    IManifestWriterProtocol,
)
from .taxonomy_animator_constant import (
    ANIMATION_TYPE_BRUSH,
    ANIMATION_TYPE_DRAG,
    ANIMATION_TYPE_NONE,
    KNOWN_ANIMATION_TYPES,
)
from .taxonomy_animator_error import (
    AnimatorError,
    AnimatorManifestError,
    BrushPathError,
    DragPathError,
    KeyframeInterpolationError,
    TrajectoryGenerationError,
)
from .taxonomy_animator_vo import (
    AnimatorLayerManifestVO,
    AnimatorManifestVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    FrameNumber,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)

__all__ = [
    "ANIMATION_TYPE_BRUSH",
    "ANIMATION_TYPE_DRAG",
    "ANIMATION_TYPE_NONE",
    "KNOWN_ANIMATION_TYPES",
    "AnimatorAggregate",
    "AnimatorError",
    "AnimatorIManifestWriterProtocol",
    "AnimatorLayerManifestVO",
    "AnimatorManifestError",
    "AnimatorManifestVO",
    "BrushKeyframeVO",
    "BrushPathError",
    "DragKeyframeVO",
    "DragPathError",
    "FrameNumber",
    "FrameRangeVO",
    "IAnimateBrushProtocol",
    "IDragPathGeneratorProtocol",
    "IManifestWriterProtocol",
    "KeyframeInterpolationError",
    "MotionKeyframeVO",
    "SourceDirectionVO",
    "TrajectoryGenerationError",
]

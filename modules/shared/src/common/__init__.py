"""
Module: shared.common

Purpose:
    Cross-cutting shared types (base VOs, entities, errors, events, contracts) used by ALL feature modules.

Scope:
    Only genuinely cross-cutting types live here. Feature-specific types
    belong in their respective shared/src/<feature>/ directories.
"""

from .taxonomy_base_vo import CameraKeyframe, CompositionOrder, ContentType, ZLayer
from .taxonomy_common_constant import DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH
from .taxonomy_common_vo import (
    BlendMode,
    CursorConfig,
    Bounds,
    Duration,
    EasingType,
    FilePath,
    FrameCount,
    FrameRate,
    LayerKind,
    PixelDimension,
    Resolution,
    RevealStyle,
    Vector2,
    ViewportCoordinate,
    WorldCoordinate,
    Opacity,
    Rect2D,
    Uuid,
)
from .taxonomy_manifest_vo import CompositorManifest, LayerManifest
from .taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from .taxonomy_pipeline_state_error import PipelineCancelledError
from .taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)
from .taxonomy_xdg_paths_vo import XDGPaths

__all__ = [
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_WIDTH",
    "BlendMode",
    "CameraKeyframe",
    "CompositionOrder",
    "ContentType",
    "CursorConfig",
    "Bounds",
    "CompositorManifest",
    "Duration",
    "EasingType",
    "FilePath",
    "FrameCount",
    "FrameRate",
    "LayerKind",
    "PixelDimension",
    "Resolution",
    "RevealStyle",
    "Vector2",
    "ViewportCoordinate",
    "WorldCoordinate",
    "ZLayer",
    "LayerManifest",
    "ManifestPathVO",
    "Opacity",
    "PipelineCancelledError",
    "PipelineProgress",
    "PipelineStage",
    "PsdFilePathVO",
    "PsdToMp4Config",
    "Rect2D",
    "Uuid",
    "XDGPaths",
]

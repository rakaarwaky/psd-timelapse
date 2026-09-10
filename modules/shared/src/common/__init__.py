"""
Module: shared.common

Purpose:
    Cross-cutting shared types (base VOs, entities, errors, events, contracts) used by ALL feature modules.

Scope:
    Only genuinely cross-cutting types live here. Feature-specific types
    belong in their respective shared/src/<feature>/ directories.
"""

from .taxonomy_common_constant import (
    APP_NAME,
    DEFAULT_FPS,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
)
from .taxonomy_common_error import (
    CommonDomainError,
    ConfigurationError,
    DomainValidationError,
    PipelineTimeoutError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from .taxonomy_common_vo import (
    BlendMode,
    Bounds,
    Duration,
    FilePath,
    FrameCount,
    FrameRate,
    Opacity,
    Rect2D,
    Uuid,
)
from .taxonomy_manifest_vo import LayerManifest, ScriptingManifest
from .taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from .taxonomy_pipeline_state_error import (
    PipelineCancelledError,
    PipelineStateError,
)
from .taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)
from .taxonomy_xdg_paths_vo import XDGPaths

__all__ = [
    "APP_NAME",
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_WIDTH",
    "BlendMode",
    "Bounds",
    "CommonDomainError",
    "ConfigurationError",
    "DomainValidationError",
    "Duration",
    "FilePath",
    "FrameCount",
    "FrameRate",
    "LayerManifest",
    "ManifestPathVO",
    "Opacity",
    "PipelineCancelledError",
    "PipelineProgress",
    "PipelineStage",
    "PipelineStateError",
    "PipelineTimeoutError",
    "PsdFilePathVO",
    "PsdToMp4Config",
    "Rect2D",
    "ResourceConflictError",
    "ResourceNotFoundError",
    "ScriptingManifest",
    "Uuid",
    "XDGPaths",
]

"""
Module: shared.common

Purpose:
    Cross-cutting shared types (base VOs, entities, errors, events, contracts) used by ALL feature modules.

Scope:
    Only genuinely cross-cutting types live here. Feature-specific types
    belong in their respective shared/src/<feature>/ directories.
"""

from .taxonomy_base_vo import CameraKeyframe, CompositionOrder, ZLayer
from .taxonomy_common_constant import DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH
from .taxonomy_common_vo import (
    BlendMode,
    ContentType,
    CursorConfig,
    Duration,
    EasingType,
    FrameRate,
    LayerKind,
    PixelDimension,
    RevealStyle,
    Resolution,
    Vector2,
    ViewportCoordinate,
    WorldCoordinate,
)

__all__ = [
    "BlendMode",
    "ContentType",
    "ZLayer",
    "CompositionOrder",
    "CameraKeyframe",
    "EasingType",
    "RevealStyle",
    "LayerKind",
    "Vector2",
    "Resolution",
    "PixelDimension",
    "WorldCoordinate",
    "ViewportCoordinate",
    "Duration",
    "FrameRate",
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_WIDTH",
    "CursorConfig",
]

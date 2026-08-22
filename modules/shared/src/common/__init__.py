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
    Resolution,
    RevealStyle,
    Vector2,
    ViewportCoordinate,
    WorldCoordinate,
)

__all__ = [
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_WIDTH",
    "BlendMode",
    "CameraKeyframe",
    "CompositionOrder",
    "ContentType",
    "CursorConfig",
    "Duration",
    "EasingType",
    "FrameRate",
    "LayerKind",
    "PixelDimension",
    "Resolution",
    "RevealStyle",
    "Vector2",
    "ViewportCoordinate",
    "WorldCoordinate",
    "ZLayer",
]

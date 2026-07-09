"""
Module: shared.common

Purpose:
    Cross-cutting shared types (base VOs, entities, errors, events, contracts)
    used by ALL feature modules.

Scope:
    Only genuinely cross-cutting types live here. Feature-specific types
    belong in their respective shared/src/<feature>/ directories.
"""

# Taxonomy - Base types (explicit imports per AES203)
from .taxonomy_base_vo import CameraKeyframe, CompositionOrder, ZLayer
from .taxonomy_common_vo import (
    BlendMode,
    ContentType,
    Duration,
    EasingType,
    FrameRate,
    LayerKind,
    PixelDimension,
    RevealStyle,
    Resolution,
    Vector2,
    WorldCoordinate,
)

__all__ = [
    # Base taxonomy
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
    "Duration",
    "FrameRate",
]

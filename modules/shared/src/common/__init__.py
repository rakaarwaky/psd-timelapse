"""
Module: shared.common

Tujuan:
    Menyediakan shared types (taxonomy/contract) yang digunakan oleh semua feature modules.

Masalah:
    Tanpa central shared types, setiap module akan mendefinisikan ulang types yang sama,
    menyebabkan duplication dan inconsistency.

Solusi:
    Mendefinisikan common types sebagai single source of truth untuk base VOs, entities,
    errors, events, dan contract interfaces yang dibutuhkan lintas feature.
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
from .taxonomy_document_vo import (
    BaseValueObject,
    ByteSize,
    Color,
    ColorMode,
    DocumentConfig,
    FilePath,
    IdentityMetadata,
    LayerId,
    Opacity,
    PersistentIdentity,
    Timestamp,
    Uuid,
)
from .taxonomy_document_entity import DocumentEntity
from .taxonomy_layer_vo import (
    LayerConfig,
    LayerCount,
    LayerName,
    LayerOpacity,
    LayerPosition,
    LayerVisibility,
)
from .taxonomy_layer_entity import VisualHierarchy, VisualLayer

__all__ = [
    # Base taxonomy
    "BaseValueObject",
    "BlendMode",
    "Opacity",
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
    # Common VOs
    "Uuid",
    "Timestamp",
    "LayerId",
    "FilePath",
    "ByteSize",
    "Color",
    "ColorMode",
    # Layer taxonomy
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
    "VisualLayer",
    "VisualHierarchy",
    # Document taxonomy
    "DocumentConfig",
    "IdentityMetadata",
    "PersistentIdentity",
    "DocumentEntity",
]

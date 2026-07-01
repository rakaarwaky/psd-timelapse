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

# Taxonomy - Base types
from .taxonomy_base_vo import *
from .taxonomy_base_entity import *
from .taxonomy_common_vo import *
from .taxonomy_document_vo import *
from .taxonomy_document_entity import *
from .taxonomy_layer_vo import *
from .taxonomy_layer_entity import *

# Contract - Ports and protocols
try:
    from .contract_animator_port_protocol import *
except ImportError:
    pass

try:
    from .contract_ports import *
except ImportError:
    pass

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

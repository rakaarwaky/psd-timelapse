"""Goal: Document domain exports."""

from __future__ import annotations

# Value Objects
from .Document_vo import (
    Uuid,
    WorldId,
    LayerId,
    Timestamp,
    Point2D,
    ByteSize,
    FilePath,
    DotsPerInch,
    Color,
    ColorTuple,
    ColorMode,
    Opacity,
    BaseValueObject,
    IdentityMetadata,
    PersistentIdentity,
    DocumentConfig,
    LayerCount,
)

# Entities
from .Document_entity import DocumentEntity

# Errors
from .Document_error import (
    PSDParseErrorCategory,
    PSDFileNotFoundError,
    PSDFileTooLargeError,
    UnsupportedFormatError,
    PSDParseFailedError,
    LayerExtractionFailedError,
    PSDParseTimeoutError,
)

# Events
from .Scripting_event import (
    PSDParsedEvent,
    LayerAnalyzedEvent,
    TimelineGeneratedEvent,
    ScriptingFailedEvent,
)

__all__ = [
    # Value Objects
    "Uuid",
    "WorldId",
    "LayerId",
    "Timestamp",
    "Point2D",
    "ByteSize",
    "FilePath",
    "DotsPerInch",
    "Color",
    "ColorTuple",
    "ColorMode",
    "Opacity",
    "BaseValueObject",
    "IdentityMetadata",
    "PersistentIdentity",
    "DocumentConfig",
    "LayerCount",
    # Entities
    "DocumentEntity",
    # Errors
    "PSDParseErrorCategory",
    "PSDFileNotFoundError",
    "PSDFileTooLargeError",
    "UnsupportedFormatError",
    "PSDParseFailedError",
    "LayerExtractionFailedError",
    "PSDParseTimeoutError",
    # Events
    "PSDParsedEvent",
    "LayerAnalyzedEvent",
    "TimelineGeneratedEvent",
    "ScriptingFailedEvent",
]

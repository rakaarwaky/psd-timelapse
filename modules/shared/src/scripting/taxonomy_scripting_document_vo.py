# PURPOSE: Document value objects: Timestamp, Uuid

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, Optional, Tuple, Type
from uuid import UUID, uuid4

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import LayerCount

_DOCUMENT_COMPATIBILITY_EXPORTS = (LayerCount,)


# ── Identifiers ──


@dataclass(frozen=True)
class Uuid:
    """Domain UUID wrapper."""

    value: UUID

    def __init__(self, value: object = None):
        if isinstance(value, UUID):
            object.__setattr__(self, "value", value)
        elif isinstance(value, str):
            object.__setattr__(self, "value", UUID(value))
        else:
            object.__setattr__(self, "value", uuid4())

    def __str__(self) -> str:
        return str(self.value)


WorldId = Uuid
LayerId = Uuid


# ── Timestamp ──


@dataclass(frozen=True)
class Timestamp:
    """Immutable timestamp wrapper."""

    value: datetime

    def __init__(self, value: Optional[datetime] = None):
        if value is None:
            value = datetime.now(timezone.utc)
        object.__setattr__(self, "value", value)

    @classmethod
    def now(cls) -> "Timestamp":
        return cls()

    @classmethod
    def zero(cls) -> "Timestamp":
        return cls(datetime(2000, 1, 1, tzinfo=timezone.utc))

    def to_dict(self) -> Dict[str, str]:
        return {"timestamp": self.value.isoformat()}

    @classmethod
    def from_dict(cls: Type["Timestamp"], data: Dict[str, str]) -> "Timestamp":
        return cls(datetime.fromisoformat(data["timestamp"]))


@dataclass(frozen=True)
class Point2D:
    """2D point value object."""

    x: float = 0.0
    y: float = 0.0


# ── ByteSize ──


@dataclass(frozen=True)
class ByteSize:
    """Byte size value object."""

    bytes: int = 0

    def __post_init__(self):
        if self.bytes < 0:
            object.__setattr__(self, "bytes", 0)

    @classmethod
    def from_mb(cls, mb: float) -> "ByteSize":
        return cls(bytes=int(mb * 1024 * 1024))

    @property
    def mb(self) -> float:
        return self.bytes / (1024 * 1024)

    @property
    def megabytes(self) -> float:
        return self.mb

    @property
    def value(self) -> int:
        return self.bytes

    def to_dict(self) -> Dict[str, int]:
        return {"bytes": self.bytes}

    @classmethod
    def from_dict(cls: Type["ByteSize"], data: Dict[str, int]) -> "ByteSize":
        return cls(bytes=int(data.get("bytes", 0)))


# ── FilePath ──


@dataclass(frozen=True)
class FilePath:
    """File path value object."""

    path: str = ""

    @property
    def filename(self) -> str:
        return (
            self.path.rsplit("/", 1)[-1]
            if "/" in self.path
            else self.path.rsplit("\\", 1)[-1]
        )

    @property
    def directory(self) -> str:
        return self.path.rsplit("/", 1)[0] if "/" in self.path else ""

    @property
    def exists(self) -> bool:
        import os

        return os.path.exists(self.path)

    def to_dict(self) -> Dict[str, str]:
        return {"path": self.path}

    @classmethod
    def from_dict(cls: Type["FilePath"], data: Dict[str, str]) -> "FilePath":
        return cls(path=data.get("path", ""))


# ── DPI ──


@dataclass(frozen=True)
class DotsPerInch:
    """DPI value object."""

    value: int = 72

    @classmethod
    def default_screen(cls) -> "DotsPerInch":
        return cls(value=72)

    @classmethod
    def print_quality(cls) -> "DotsPerInch":
        return cls(value=300)

    def pixels_to_inches(self, pixels: int) -> float:
        return pixels / self.value if self.value > 0 else 0.0


# ── Color ──

ColorTuple = Tuple[int, int, int, int]


@dataclass(frozen=True)
class Color:
    """RGBA color value object."""

    r: int = 255
    g: int = 255
    b: int = 255
    a: int = 255

    @classmethod
    def white(cls) -> "Color":
        return cls(255, 255, 255, 255)

    @classmethod
    def black(cls) -> "Color":
        return cls(0, 0, 0, 255)

    @classmethod
    def transparent(cls) -> "Color":
        return cls(0, 0, 0, 0)

    def to_dict(self) -> Dict[str, int]:
        return {"r": self.r, "g": self.g, "b": self.b, "a": self.a}

    @classmethod
    def from_dict(cls: Type["Color"], data: Dict[str, int]) -> "Color":
        return cls(
            r=data.get("r", 255),
            g=data.get("g", 255),
            b=data.get("b", 255),
            a=data.get("a", 255),
        )


class ColorMode(Enum):
    """Color space modes."""

    RGB = "rgb"
    RGBA = "rgba"
    GRAYSCALE = "grayscale"
    CMYK = "cmyk"


# ── Opacity ──


@dataclass(frozen=True)
class Opacity:
    """Opacity value (0.0 - 1.0)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @classmethod
    def full(cls) -> "Opacity":
        return cls(1.0)

    @classmethod
    def transparent(cls) -> "Opacity":
        return cls(0.0)

    @classmethod
    def from_percentage(cls, pct: float) -> "Opacity":
        return cls(pct / 100.0)

    @property
    def is_transparent(self) -> bool:
        return self.value == 0.0

    @property
    def is_opaque(self) -> bool:
        return self.value >= 1.0

    def to_dict(self) -> Dict[str, float]:
        return {"value": self.value}

    @classmethod
    def from_dict(cls: Type["Opacity"], data: Dict[str, float]) -> "Opacity":
        return cls(value=data.get("value", 1.0))


# ── Base Value Object ──


class BaseValueObject:
    """Base class for all value objects."""

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, BaseValueObject):
            return False
        return self.__dict__ == other.__dict__

    def __hash__(self) -> int:
        return hash(tuple(sorted(self.__dict__.items())))


# ── Identity Metadata ──


@dataclass(frozen=True)
class IdentityMetadata:
    """Identity lifecycle metadata."""

    created_at: Timestamp
    updated_at: Timestamp
    version: int


# ── Persistent Identity ──


@dataclass(frozen=True)
class PersistentIdentity:
    """Concrete persistent identity with UUID, name, and lifecycle management."""

    uuid: Uuid
    name: str
    category: str
    status: str = "active"
    metadata: Optional[IdentityMetadata] = None
    relationships: Dict[str, str] = field(default_factory=dict)


# ── Document Config ──


@dataclass(frozen=True)
class DocumentConfig:
    """Default document configuration."""

    default_units: str = "inches"
    default_is_parsed: bool = False


# ── Generic wrapper VOs (AES402 compliance) ──


@dataclass(frozen=True)
class ScriptContentVO:
    """Generated script content string."""

    value: str = ""


@dataclass(frozen=True)
class LayerNameMapVO:
    """Mapping of layer IDs to layer names."""

    data: dict = field(default_factory=dict)


__all__ = [
    # Identifiers
    "Uuid",
    "WorldId",
    "LayerId",
    # Time
    "Timestamp",
    "Point2D",
    # File
    "ByteSize",
    "FilePath",
    # Visual
    "DotsPerInch",
    "Color",
    "ColorTuple",
    "ColorMode",
    "Opacity",
    # Base
    "BaseValueObject",
    # Identity
    "IdentityMetadata",
    "PersistentIdentity",
    # Config
    "DocumentConfig",
    # Cross-domain
    *(export.__name__ for export in _DOCUMENT_COMPATIBILITY_EXPORTS),
    # Generic wrappers
    "ScriptContentVO",
    "LayerNameMapVO",
]

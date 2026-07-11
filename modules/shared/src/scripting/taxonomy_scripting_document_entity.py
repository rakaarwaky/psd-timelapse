# PURPOSE: Document entity for PSD file representation

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias
from uuid import UUID

# Sibling imports (vertical slice - from taxonomy_scripting_document_vo)
from .taxonomy_scripting_document_vo import (
    ByteSize,
    FilePath,
    Uuid,
    WorldId,
    Timestamp,
    Color,
    ColorMode,
    DotsPerInch,
    LayerCount,
    DocumentConfig,
)

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import PixelDimension
from ..common.taxonomy_base_entity import BaseEntity

# ── Entity-local type aliases (wrap primitives per AES401) ──
MetadataKey: TypeAlias = str
DimensionUnit: TypeAlias = str
PhysicalDimension: TypeAlias = float
SerializationMap: TypeAlias = dict


@dataclass
class DocumentEntity(BaseEntity):
    """Document Entity — represents a parsed PSD file."""

    world_id: WorldId
    filepath: FilePath
    document_id: Uuid = field(default_factory=Uuid)
    resolution: PixelDimension = field(default_factory=PixelDimension.zero)
    dpi: DotsPerInch = field(default_factory=DotsPerInch.default_screen)
    color_mode: ColorMode = ColorMode.RGB
    background_color: Color = field(default_factory=Color.white)
    layer_count: LayerCount = field(default_factory=LayerCount)
    file_size: ByteSize = field(default_factory=lambda: ByteSize(bytes=0))
    created_at: Timestamp = field(default_factory=Timestamp.zero)
    modified_at: Timestamp = field(default_factory=Timestamp.zero)
    config: DocumentConfig = field(default_factory=DocumentConfig)
    parsing_errors: Sequence[str] = field(default_factory=list)
    metadata: Mapping[str, object] = field(default_factory=dict)

    @property
    def is_parsed(self) -> bool:
        return self.config.default_is_parsed

    @property
    def id(self) -> Uuid:
        return self.document_id

    @property
    def filename(self) -> str:
        return str(self.filepath.filename)

    @property
    def width(self) -> int:
        return int(self.resolution.width)

    @property
    def height(self) -> int:
        return int(self.resolution.height)

    @property
    def is_valid(self) -> bool:
        return (
            self.filepath.exists
            and self.width > 0
            and self.height > 0
            and len(self.parsing_errors) == 0
        )

    def get_physical_dimensions(
        self, units: DimensionUnit | None = None
    ) -> tuple[PhysicalDimension, PhysicalDimension]:
        cfg = DocumentConfig()
        unit = units or cfg.default_units
        width_in = self.dpi.pixels_to_inches(self.width)
        height_in = self.dpi.pixels_to_inches(self.height)
        if unit == "cm":
            return (width_in * 2.54, height_in * 2.54)
        elif unit == "mm":
            return (width_in * 25.4, height_in * 25.4)
        return (width_in, height_in)

    def contains_point(self, x: PhysicalDimension, y: PhysicalDimension) -> bool:
        return 0 <= x <= self.width and 0 <= y <= self.height

    def get_normalized_position(self, x: PhysicalDimension, y: PhysicalDimension) -> tuple[PhysicalDimension, PhysicalDimension]:
        if self.width <= 0 or self.height <= 0:
            return (0.0, 0.0)
        return (x / self.width, y / self.height)

    def add_metadata(self, key: MetadataKey, value: object) -> None:
        self.metadata[key] = value

    def get_metadata(self, key: MetadataKey, default: object = None) -> object:
        return self.metadata.get(key, default)

    def to_dict(self) -> SerializationMap:
        return {
            "id": self.document_id,
            "world_id": self.world_id,
            "path": self.filepath.to_dict(),
            "dims": {"w": self.width, "h": self.height},
            "dpi": self.dpi.value,
            "color_mode": self.color_mode.value,
            "bg_color": self.background_color.to_dict(),
            "layers": self.layer_count.count,
            "size": self.file_size.to_dict(),
            "parsed": self.is_parsed,
            "errors": self.parsing_errors,
        }

    @classmethod
    def from_dict(cls, data) -> "DocumentEntity":
        dims = data.get("dims", {})
        return cls(
            document_id=Uuid(UUID(str(data["id"]))),
            world_id=WorldId(UUID(str(data["world_id"]))),
            filepath=FilePath.from_dict(data.get("path", {})),
            resolution=PixelDimension(
                width=int(dims.get("w", 0)), height=int(dims.get("h", 0))
            ),
            dpi=DotsPerInch(int(data.get("dpi", 72))),
            color_mode=ColorMode(str(data.get("color_mode", "RGB"))),
            background_color=Color.from_dict(data.get("bg_color", {})),
            layer_count=LayerCount(count=int(data.get("layers", 0))),
            file_size=ByteSize.from_dict(data.get("size", {})),
            created_at=Timestamp.from_dict(data.get("created", {})),
            modified_at=Timestamp.from_dict(data.get("modified", {})),
            config=DocumentConfig(default_is_parsed=bool(data.get("parsed", False))),
            parsing_errors=list(data.get("errors", [])),
            metadata=dict(data.get("meta", {})),
        )


@dataclass
class LayerEntity:
    layer_id: object = None
    name: object = None
    layer_type: object = None
    transform: object = None
    visible: bool = True
    blend_mode: object = None
    is_group: bool = False
    metadata: dict = field(default_factory=dict)

    def __init__(
        self,
        layer_id: object = None,
        name: object = None,
        layer_type: object = None,
        transform: object = None,
        visible: bool = True,
        blend_mode: object = None,
        is_group: bool = False,
        metadata: dict = None,
        id: object = None,
    ) -> None:
        self.layer_id = layer_id or id
        self.name = name
        self.layer_type = layer_type
        self.transform = transform
        self.visible = visible
        self.blend_mode = blend_mode
        self.is_group = is_group
        self.metadata = metadata if metadata is not None else {}

    @property
    def id(self) -> object:
        return self.layer_id


@dataclass
class ChangeEntry:
    entity_id: object
    change_type: str = ""
    details: dict = field(default_factory=dict)


__all__ = [
    "DocumentEntity",
    "LayerEntity",
    "ChangeEntry",
]

# PURPOSE: World entity representing the full PSD canvas

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type
from uuid import UUID

# Cross-domain imports
from .taxonomy_camera_vo import WorldCoordinate, PixelDimension
from .taxonomy_common_vo import (
    Uuid,
    Timestamp,
    PersistentIdentity,
    DotsPerInch,
)
from .taxonomy_base_entity import BaseEntity
from .taxonomy_document_entity import DocumentEntity
from .taxonomy_layer_entity import VisualLayer


class SceneEntity:
    """Placeholder scene aggregate for world composition."""

    root_layers: list = []
    _layer_map: dict = {}


class TimelineEntity:
    """Placeholder timeline aggregate for action sequencing."""

    def get_actions(self): ...
    def remove_actions_for_layer(self, layer_id: str) -> None: ...


@dataclass
class WorldEntity(BaseEntity):
    """World Entity — ultimate container for Document, Scene, and Timeline."""

    resolution: PixelDimension
    identity: PersistentIdentity
    dpi: DotsPerInch = field(default_factory=DotsPerInch.default_screen)
    scene: Optional[SceneEntity] = None
    timeline: Optional[TimelineEntity] = None
    document: Optional[DocumentEntity] = None
    created_at: Timestamp = field(default_factory=Timestamp.now)
    updated_at: Timestamp = field(default_factory=Timestamp.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return str(self.identity.uuid)

    @property
    def width(self) -> int:
        return self.resolution.width

    @property
    def height(self) -> int:
        return self.resolution.height

    @property
    def dimensions(self) -> tuple[int, int]:
        return (int(self.resolution.width), int(self.resolution.height))

    @property
    def aspect_ratio(self) -> float:
        return self.resolution.aspect_ratio

    @property
    def center(self) -> WorldCoordinate:
        return WorldCoordinate(x=self.width / 2, y=self.height / 2)

    @property
    def is_valid(self) -> bool:
        return (
            self.width > 0
            and self.height > 0
            and self.scene is not None
            and self.timeline is not None
        )

    def update_dimensions(self, width: int, height: int) -> None:
        object.__setattr__(
            self, "resolution", PixelDimension(width=width, height=height)
        )
        object.__setattr__(self, "updated_at", Timestamp.now())

    def validate_timeline_integrity(self) -> List[str]:
        """Cross-boundary integrity check: timeline actions must reference existing layers."""
        issues = []
        if self.scene is None or self.timeline is None:
            issues.append("Missing scene or timeline")
            return issues
        scene_layer_ids = set()
        if hasattr(self.scene, "get_all_layers"):
            scene_layer_ids = {layer.layer_id for layer in self.scene.get_all_layers()}
        for action in self.timeline.get_actions():
            if hasattr(action, "layer_id") and action.layer_id:
                if action.layer_id not in scene_layer_ids:
                    issues.append(
                        f"Action references non-existent layer: {action.layer_id}"
                    )
        return issues

    def add_layer(self, layer: VisualLayer) -> bool:
        if self.scene is None:
            return False
        if hasattr(layer, "world_id"):
            layer.world_id = str(self.identity.uuid)
        self.scene.root_layers.append(layer)
        if hasattr(self.scene, "calculate_register_layer"):
            self.scene.calculate_register_layer(layer)
        return True

    def remove_layer(self, layer_id: str) -> bool:
        if self.scene is None:
            return False
        layer = self.scene._layer_map.pop(layer_id, None)
        success = layer is not None
        if success and layer in self.scene.root_layers:
            self.scene.root_layers.remove(layer)
        if (
            success
            and self.timeline
            and hasattr(self.timeline, "remove_actions_for_layer")
        ):
            self.timeline.remove_actions_for_layer(layer_id)
        return success

    def to_dict(self) -> Dict[str, Any]:
        return {
            "identity": {
                "uuid": str(self.identity.uuid),
                "name": self.identity.name,
                "category": self.identity.category,
                "status": self.identity.status,
            },
            "res": {"w": self.resolution.width, "h": self.resolution.height},
            "dpi": self.dpi.value,
            "created": {"timestamp": self.created_at.value.isoformat()},
            "updated": {"timestamp": self.updated_at.value.isoformat()},
            "meta": self.metadata,
        }

    @classmethod
    def from_dict(cls: Type["WorldEntity"], data: Dict[str, Any]) -> "WorldEntity":
        ident = data["identity"]
        dims = data.get("res", {})
        return cls(
            identity=PersistentIdentity(
                uuid=Uuid(UUID(str(ident["uuid"]))),
                name=ident["name"],
                category=ident["category"],
                status=ident.get("status", "active"),
            ),
            resolution=PixelDimension(
                width=int(dims.get("w", 0)), height=int(dims.get("h", 0))
            ),
            dpi=DotsPerInch(int(data.get("dpi", 72))),
            created_at=Timestamp.from_dict(data.get("created", {})),
            updated_at=Timestamp.from_dict(data.get("updated", {})),
            metadata=dict(data.get("meta", {})),
        )


__all__ = [
    "WorldEntity",
]

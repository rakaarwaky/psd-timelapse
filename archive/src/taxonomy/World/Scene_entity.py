"""Goal: Scene entity and Timeline entity — state management only, all value objects imported."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Type
from uuid import UUID

# Cross-domain imports — use taxonomy primitives to avoid circular imports
from src.taxonomy._01_value_objects.Animation_Frames import FrameCount
from src.taxonomy._01_value_objects.Temporal_Domain import Duration, FrameRate
from src.taxonomy._01_value_objects.Animation_Actions import TimelineAction
from src.taxonomy._01_value_objects.Narrative_Domain import NarrativeDecision
from src.taxonomy._01_value_objects.Core_Primitives import PersistentIdentity, Uuid
from src.domain.Base.Base_entity import BaseEntity
from src.domain.Layer.Layer_entity import VisualLayer


# ── Scene Config ──


@dataclass(frozen=True)
class SceneConfig:
    """Default scene configuration."""

    default_is_active: bool = False


# ── Scene Entity ──


@dataclass
class SceneEntity(BaseEntity):
    """Scene Entity — consistency boundary for visual composition."""

    identity: PersistentIdentity
    root_layers: List[VisualLayer] = field(default_factory=list)
    _layer_map: Dict[str, VisualLayer] = field(default_factory=dict, repr=False)
    config: SceneConfig = field(default_factory=SceneConfig)

    @property
    def id(self) -> str:
        return str(self.identity.uuid)

    @property
    def name(self) -> str:
        return self.identity.name

    @property
    def layer_count(self) -> int:
        return len(self._layer_map)

    @property
    def has_content(self) -> bool:
        return self.layer_count > 0

    @property
    def is_active(self) -> bool:
        return self.config.default_is_active

    def get_all_layers(self) -> List[VisualLayer]:
        return list(self._layer_map.values())

    def iterate_visible(self) -> List[VisualLayer]:
        return [
            layer
            for layer in self._layer_map.values()
            if getattr(layer, "is_visible", True)
        ]

    def calculate_register_layer(self, layer: VisualLayer) -> None:
        self._layer_map[str(layer.id)] = layer

    def add_layer(self, layer: VisualLayer) -> None:
        self.root_layers.append(layer)
        self.calculate_register_layer(layer)

    def remove_layer(self, layer_id: str) -> bool:
        if layer_id in self._layer_map:
            del self._layer_map[layer_id]
            self.root_layers = [
                layer for layer in self.root_layers if str(layer.id) != layer_id
            ]
            return True
        return False

    def get_layer(self, layer_id: str) -> Optional[VisualLayer]:
        return self._layer_map.get(layer_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "identity": {
                "uuid": str(self.identity.uuid),
                "name": self.identity.name,
                "category": self.identity.category,
                "status": self.identity.status,
            },
            "roots": [layer.to_dict() for layer in self.root_layers],
            "active": self.is_active,
        }

    @classmethod
    def from_dict(cls: Type["SceneEntity"], data: Dict[str, Any]) -> "SceneEntity":
        ident = data["identity"]
        return cls(
            identity=PersistentIdentity(
                uuid=Uuid(UUID(str(ident["uuid"]))),
                name=ident["name"],
                category=ident["category"],
                status=ident.get("status", "active"),
            ),
            root_layers=[],
            config=SceneConfig(default_is_active=bool(data.get("active", False))),
        )


# ── Timeline Entity ──


@dataclass(frozen=True)
class TimelineEntity:
    """Timeline Entity — consistency boundary for action sequencing."""

    id: str
    actions: List[TimelineAction] = field(default_factory=list)
    narrative_decisions: List[NarrativeDecision] = field(default_factory=list)
    total_duration: Optional[Duration] = None
    frame_rate: FrameRate = field(default_factory=lambda: FrameRate(30))

    @property
    def total_frames(self) -> FrameCount:
        if self.total_duration and self.frame_rate:
            return FrameCount(
                count=int(self.total_duration.seconds * self.frame_rate.fps)
            )
        return FrameCount(count=0)

    def add_action(self, action: TimelineAction) -> None:
        object.__getattribute__(self, "actions").append(action)

    def add_decision(self, decision: NarrativeDecision) -> None:
        object.__getattribute__(self, "narrative_decisions").append(decision)

    def get_actions(self) -> List[TimelineAction]:
        return list(object.__getattribute__(self, "actions"))

    def remove_actions_for_layer(self, layer_id: str) -> int:
        actions = object.__getattribute__(self, "actions")
        before = len(actions)
        filtered = [a for a in actions if getattr(a, "layer_id", None) != layer_id]
        object.__setattr__(self, "actions", filtered)
        return before - len(filtered)


__all__ = [
    "SceneEntity",
    "TimelineEntity",
]

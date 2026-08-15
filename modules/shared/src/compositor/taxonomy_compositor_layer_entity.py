# PURPOSE: Layer entity with hierarchy, blend mode, visibility

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias

# Sibling imports (vertical slice - from taxonomy_compositor_layer_vo)
from .taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility, LayerConfig

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import LayerId, BlendMode, Bounds
from ..common.taxonomy_base_vo import ContentType, ZLayer, CompositionOrder
from ..common.taxonomy_base_entity import BaseEntity

# ── Entity-local type aliases (wrap primitives per AES401) ──
HierarchyIdentifier: TypeAlias = str
LayerIndex: TypeAlias = int
SerializationMap: TypeAlias = dict


# ── Visual Layer ──


@dataclass(kw_only=True)
class VisualLayer(BaseEntity):
    """A layer in the visual composition hierarchy."""

    layer_id: LayerId
    name: LayerName
    z_layer: ZLayer
    content_type: ContentType = ContentType.CONTENT
    visibility: LayerVisibility = field(default_factory=LayerVisibility)
    opacity: LayerOpacity = field(default_factory=LayerOpacity.full)
    blend_mode: BlendMode = BlendMode.NORMAL
    bounds: Bounds = field(default_factory=Bounds)
    parent_id: LayerId | None = None
    children: Sequence[LayerId] = field(default_factory=list)

    @property
    def id(self) -> LayerId:
        return self.layer_id

    @property
    def z_index(self) -> ZLayer:
        return self.z_layer

    @property
    def center(self) -> object:
        x = self.bounds.x + self.bounds.width / 2.0
        y = self.bounds.y + self.bounds.height / 2.0
        from modules.shared.src.scripting.taxonomy_scripting_document_vo import Point2D
        return Point2D(x=x, y=y)

    @property
    def is_visible(self) -> bool:
        return bool(self.visibility.is_visible)

    @property
    def is_locked(self) -> bool:
        return self.content_type == ContentType.EFFECT

    def to_dict(self) -> SerializationMap:
        return {
            "id": self.layer_id.value,
            "name": self.name.display_name,
            "z": self.z_layer.value,
            "type": self.content_type.value,
            "visible": self.visibility.is_visible,
            "opacity": self.opacity.value,
            "blend": self.blend_mode.value,
            "parent": self.parent_id.value if self.parent_id else None,
            "children": [c.value for c in self.children],
        }

    @classmethod
    def from_dict(cls, data) -> "VisualLayer":
        return cls(
            layer_id=LayerId(data["id"]),
            name=LayerName(value=data.get("name", "Layer")),
            z_layer=ZLayer(data.get("z", 0)),
            content_type=ContentType(data.get("type", "content")),
            opacity=LayerOpacity(value=data.get("opacity", 1.0)),
            blend_mode=BlendMode(data.get("blend", "normal")),
            parent_id=LayerId(data["parent"]) if data.get("parent") else None,
            children=[LayerId(c) for c in data.get("children", [])],
        )


# ── Visual Hierarchy ──


@dataclass(kw_only=True)
class VisualHierarchy(BaseEntity):
    """Manages rigid visual stacking hierarchy (Z-Index)."""

    hierarchy_id: HierarchyIdentifier
    layers: Mapping[str, VisualLayer] = field(default_factory=dict)
    composition_order: CompositionOrder = CompositionOrder.BACK_TO_FRONT
    config: LayerConfig = field(default_factory=LayerConfig)

    @property
    def id(self) -> str:
        return self.hierarchy_id

    @property
    def layer_count(self) -> int:
        return len(self.layers)

    @property
    def cursor_is_topmost(self) -> bool:
        return self.config.cursor_is_topmost

    @property
    def background_is_bottommost(self) -> bool:
        return self.config.background_is_bottommost

    def to_dict(self) -> SerializationMap:
        return {
            "id": self.hierarchy_id,
            "layers": {k: v.to_dict() for k, v in self.layers.items()},
            "order": self.composition_order.value,
            "cursor_top": self.cursor_is_topmost,
            "bg_bottom": self.background_is_bottommost,
        }

    @classmethod
    def from_dict(cls, data) -> "VisualHierarchy":
        return cls(
            hierarchy_id=data["id"],
            layers={
                k: VisualLayer.from_dict(v) for k, v in data.get("layers", {}).items()
            },
            composition_order=CompositionOrder(data.get("order", "back_to_front")),
            config=LayerConfig(
                cursor_is_topmost=bool(data.get("cursor_top", True)),
                background_is_bottommost=bool(data.get("bg_bottom", True)),
            ),
        )

    def add_layer(self, layer: VisualLayer) -> None:
        object.__getattribute__(self, "layers")[str(layer.layer_id)] = layer

    def remove_layer(self, layer_id: HierarchyIdentifier) -> bool:
        layers = object.__getattribute__(self, "layers")
        if layer_id in layers:
            del layers[layer_id]
            return True
        return False

    @property
    def visible_layer_count(self) -> int:
        return len([layer for layer in self.layers.values() if layer.is_visible])


__all__ = [
    "VisualLayer",
    "VisualHierarchy",
]

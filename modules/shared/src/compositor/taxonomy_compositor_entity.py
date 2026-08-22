"""Consolidated taxonomy entity objects for the compositor domain."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum

from modules.shared.src.common.taxonomy_common_vo import (
    BlendMode,
    Bounds,
    Opacity,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CursorStyle,
    CursorTrailPoint,
    LayerName,
    LayerOpacity,
    OverlayAnchor,
    OverlayConfig,
    OverlayContent,
    OverlayType,
    TrailConfig,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerId,
    ZLayer,
)


class ContentType(Enum):
    """Layer content semantic classification type."""

    CONTENT = "content"
    BACKGROUND = "background"
    TEXTURE = "texture"
    TEXT = "text"
    SHAPE = "shape"
    IMAGE = "image"
    ADJUSTMENT = "adjustment"
    EFFECT = "effect"
    MASK = "mask"
    GROUP = "group"
    PIXEL = "pixel"
    VECTOR = "vector"
    SMART_OBJECT = "smart_object"
    UNKNOWN = "unknown"


class CompositionOrder(Enum):
    """Order for compositing visual layers."""

    BACK_TO_FRONT = "back_to_front"
    FRONT_TO_BACK = "front_to_back"


@dataclass(frozen=True)
class WorldCoordinate:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class ViewportCoordinate:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class Vector2:
    x: float = 0.0
    y: float = 0.0


@dataclass(frozen=True)
class CursorConfig:
    default_size: float = 16.0
    default_is_visible: bool = True
    default_is_active: bool = False

# ── Type Aliases ──
type HierarchyIdentifier = str
type CursorIdentifier = str
type OverlayIdentifier = str
type ToolType = str
type OverlayText = str
type FrameIndex = int
type ViewportPixel = int
type SerializationMap = dict


# ── Visual Layer & Hierarchy Entities ──


@dataclass(kw_only=True)
class VisualLayer:
    """A layer in the visual composition hierarchy."""

    layer_id: LayerId
    name: LayerName
    z_layer: ZLayer
    content_type: ContentType = ContentType.CONTENT
    opacity: LayerOpacity = field(default_factory=LayerOpacity)
    blend_mode: BlendMode = BlendMode.NORMAL
    bounds: Bounds = field(default_factory=Bounds)
    parent_id: LayerId | None = None
    children: Sequence[LayerId] = field(default_factory=list)

    @property
    def center(self) -> Vector2:
        x = self.bounds.x + self.bounds.width / 2.0
        y = self.bounds.y + self.bounds.height / 2.0
        return Vector2(x=x, y=y)

    def to_dict(self) -> SerializationMap:
        return {
            "id": self.layer_id.value,
            "name": self.name.display_name,
            "z": self.z_layer.value,
            "type": self.content_type.value,
            "opacity": self.opacity.value,
            "blend": self.blend_mode.value,
            "parent": self.parent_id.value if self.parent_id else None,
            "children": [c.value for c in self.children],
        }


@dataclass(kw_only=True)
class VisualHierarchy:
    """Manages rigid visual stacking hierarchy (Z-Index)."""

    hierarchy_id: HierarchyIdentifier
    layers: Mapping[str, VisualLayer] = field(default_factory=dict)
    composition_order: CompositionOrder = CompositionOrder.BACK_TO_FRONT

    @property
    def id(self) -> str:
        return self.hierarchy_id

    @property
    def layer_count(self) -> int:
        return len(self.layers)


# ── Cursor Entity ──


@dataclass
class CursorEntity:
    """Runtime cursor entity managing position, visibility, style, and trail."""

    cursor_id: CursorIdentifier
    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    viewport_position: ViewportCoordinate = field(default_factory=ViewportCoordinate)
    style: CursorStyle = CursorStyle.DEFAULT
    opacity: Opacity = field(default_factory=Opacity.full)
    config: CursorConfig = field(default_factory=CursorConfig)
    trail: Sequence[CursorTrailPoint] = field(default_factory=list)
    trail_config: TrailConfig = field(default_factory=TrailConfig)
    linked_tool_id: str | None = None

    @property
    def id(self) -> str:
        return self.cursor_id

    @property
    def size(self) -> float:
        return self.config.default_size

    @property
    def is_visible(self) -> bool:
        return self.config.default_is_visible

    @property
    def is_active(self) -> bool:
        return self.config.default_is_active

    @property
    def trail_enabled(self) -> bool:
        return not self.trail_config.is_disabled and self.is_active

    def move_to(
        self, world_x: float, world_y: float, viewport_x: float, viewport_y: float
    ) -> None:
        old_position = self.position
        object.__setattr__(self, "position", WorldCoordinate(x=world_x, y=world_y))
        object.__setattr__(
            self, "viewport_position", ViewportCoordinate(x=viewport_x, y=viewport_y)
        )
        if self.trail_enabled and (
            old_position.x != world_x or old_position.y != world_y
        ):
            self._record_trail_point()

    def _record_trail_point(self) -> None:
        trail = object.__getattribute__(self, "trail")
        trail.append(
            CursorTrailPoint(
                position=(self.viewport_position.x, self.viewport_position.y),
                frame=len(trail),
            )
        )
        if len(trail) > self.trail_config.max_length:
            trail.pop(0)


# ── UI Overlay Entity ──


@dataclass
class UIOverlayEntity:
    """Runtime UI overlay entity managing position, content, and visibility."""

    overlay_id: OverlayIdentifier
    overlay_type: OverlayType
    anchor: OverlayAnchor = OverlayAnchor.BOTTOM_CENTER
    position: ViewportCoordinate = field(default_factory=ViewportCoordinate)
    config: OverlayConfig = field(default_factory=OverlayConfig)
    content: OverlayContent = field(default_factory=OverlayContent)
    opacity: Opacity = field(default_factory=Opacity.full)
    start_frame: FrameIndex = 0
    end_frame: FrameIndex = 0
    metadata: Mapping[str, object] = field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.overlay_id

    @property
    def is_visible(self) -> bool:
        return self.config.default_is_visible

    @property
    def is_persistent(self) -> bool:
        return self.config.default_is_persistent

    def is_visible_at(self, frame: FrameIndex) -> bool:
        if not self.is_visible:
            return False
        if self.start_frame > 0 or self.end_frame > 0:
            if self.start_frame > 0 and frame < self.start_frame:
                return False
            if self.end_frame > 0 and frame > self.end_frame:
                return False
        return True


# ── Overlay Stack ──


@dataclass
class OverlayStack:
    """Manages stacking order and visibility of UI overlays."""

    overlays: Sequence[UIOverlayEntity] = field(default_factory=list)

    def add(self, overlay: UIOverlayEntity) -> None:
        object.__getattribute__(self, "overlays").append(overlay)

    def clear_all(self) -> None:
        object.__setattr__(self, "overlays", [])


__all__ = [
    "CursorEntity",
    "OverlayStack",
    "UIOverlayEntity",
    "VisualHierarchy",
    "VisualLayer",
]
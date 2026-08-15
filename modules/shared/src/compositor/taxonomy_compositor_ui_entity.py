# PURPOSE: UI entity for overlay and cursor rendering

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeAlias

# Sibling imports (vertical slice - from taxonomy_compositor_ui_vo)
from .taxonomy_compositor_ui_vo import (
    CursorStyle,
    CursorTrailPoint,
    OverlayType,
    OverlayAnchor,
    OverlayContent,
    CursorConfig,
    TrailConfig,
    OverlayConfig,
)

# Cross-domain imports
from ..animator.taxonomy_animator_camera_vo import WorldCoordinate, ViewportCoordinate
from ..common.taxonomy_common_vo import Opacity
from ..common.taxonomy_base_entity import BaseEntity

# ── Entity-local type aliases (wrap primitives per AES401) ──
CursorIdentifier: TypeAlias = str
OverlayIdentifier: TypeAlias = str
ToolType: TypeAlias = str
OverlayText: TypeAlias = str
FrameIndex: TypeAlias = int
ViewportPixel: TypeAlias = int


# ── Cursor Entity ──


@dataclass
class CursorEntity(BaseEntity):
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
        from ..common.taxonomy_common_vo import FrameNumber

        trail = object.__getattribute__(self, "trail")
        trail.append(
            CursorTrailPoint(
                position=self.viewport_position,
                frame=FrameNumber(value=len(trail)),
            )
        )
        if len(trail) > self.trail_config.max_length:
            trail.pop(0)

    def fade_trail(self) -> None:
        if self.trail_config.is_disabled:
            return
        trail = object.__getattribute__(self, "trail")
        faded = [
            CursorTrailPoint(
                position=tp.position,
                frame=tp.frame,
                opacity=max(0.0, tp.opacity - self.trail_config.fade_speed),
                size=tp.size,
            )
            for tp in trail
        ]
        trail[:] = [tp for tp in faded if tp.opacity > self.trail_config.min_opacity]

    def set_style(self, style: CursorStyle) -> None:
        object.__setattr__(self, "style", style)

    def set_tool_cursor(self, tool_type: ToolType) -> None:
        object.__setattr__(self, "style", CursorStyle.for_tool(tool_type))

    def show(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=True,
            default_is_active=self.config.default_is_active,
        )
        object.__setattr__(self, "config", new_cfg)

    def hide(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=False,
            default_is_active=self.config.default_is_active,
        )
        object.__setattr__(self, "config", new_cfg)

    def activate(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=self.config.default_is_visible,
            default_is_active=True,
        )
        object.__setattr__(self, "config", new_cfg)

    def deactivate(self) -> None:
        new_cfg = CursorConfig(
            default_size=self.config.default_size,
            default_is_visible=self.config.default_is_visible,
            default_is_active=False,
        )
        object.__setattr__(self, "config", new_cfg)
        object.__setattr__(self, "trail", [])

    def to_dict(self) -> dict:
        return {
            "id": self.cursor_id,
            "pos": {"x": self.position.x, "y": self.position.y},
            "vp": {"x": self.viewport_position.x, "y": self.viewport_position.y},
            "style": self.style.value,
            "opacity": self.opacity.value,
            "size": self.size,
            "visible": self.is_visible,
            "active": self.is_active,
            "trail_len": len(self.trail),
            "tool": self.linked_tool_id,
        }

    @classmethod
    def from_dict(cls, data) -> "CursorEntity":
        pos = data.get("pos", {})
        vp = data.get("vp", {})
        cursor_cfg = CursorConfig(
            default_size=data.get("size", 16.0),
            default_is_visible=data.get("visible", True),
            default_is_active=data.get("active", False),
        )
        return cls(
            cursor_id=data["id"],
            position=WorldCoordinate(x=pos.get("x", 0), y=pos.get("y", 0)),
            viewport_position=ViewportCoordinate(x=vp.get("x", 0), y=vp.get("y", 0)),
            style=CursorStyle(data.get("style", "default")),
            opacity=Opacity(value=data.get("opacity", 1.0)),
            config=cursor_cfg,
            linked_tool_id=data.get("tool"),
        )


# ── UI Overlay Entity ──


@dataclass
class UIOverlayEntity(BaseEntity):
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

    @property
    def offset_x(self) -> int:
        return self.config.default_offset_x

    @property
    def offset_y(self) -> int:
        return self.config.default_offset_y

    @property
    def width(self) -> int:
        return self.config.default_width

    @property
    def height(self) -> int:
        return self.config.default_height

    @property
    def layer_order(self) -> int:
        return self.config.default_layer_order

    @property
    def is_timed(self) -> bool:
        return bool(self.start_frame > 0 or self.end_frame > 0)

    def is_visible_at(self, frame: FrameIndex) -> bool:
        if not self.is_visible:
            return False
        if self.is_timed:
            if self.start_frame > 0 and frame < self.start_frame:
                return False
            if self.end_frame > 0 and frame > self.end_frame:
                return False
        return True

    def move_to_anchor(self, viewport_width: ViewportPixel, viewport_height: ViewportPixel) -> None:
        x, y = self.anchor.resolve_position(
            viewport_width,
            viewport_height,
            self.offset_x,
            self.offset_y,
            self.config.viewport_padding,
        )
        object.__setattr__(self, "position", ViewportCoordinate(x=x, y=y))

    def show(self) -> None:
        new_cfg = OverlayConfig(
            default_layer_order=self.config.default_layer_order,
            viewport_padding=self.config.viewport_padding,
            default_font_size=self.config.default_font_size,
            default_opacity=self.config.default_opacity,
            default_start_frame=self.config.default_start_frame,
            default_end_frame=self.config.default_end_frame,
            default_width=self.config.default_width,
            default_height=self.config.default_height,
            default_offset_x=self.config.default_offset_x,
            default_offset_y=self.config.default_offset_y,
            default_is_visible=True,
            default_is_persistent=self.config.default_is_persistent,
        )
        object.__setattr__(self, "config", new_cfg)

    def hide(self) -> None:
        new_cfg = OverlayConfig(
            default_layer_order=self.config.default_layer_order,
            viewport_padding=self.config.viewport_padding,
            default_font_size=self.config.default_font_size,
            default_opacity=self.config.default_opacity,
            default_start_frame=self.config.default_start_frame,
            default_end_frame=self.config.default_end_frame,
            default_width=self.config.default_width,
            default_height=self.config.default_height,
            default_offset_x=self.config.default_offset_x,
            default_offset_y=self.config.default_offset_y,
            default_is_visible=False,
            default_is_persistent=self.config.default_is_persistent,
        )
        object.__setattr__(self, "config", new_cfg)

    def set_text(self, text: OverlayText) -> None:
        object.__setattr__(
            self,
            "content",
            OverlayContent(
                text=text,
                font_size=self.config.default_font_size,
                color=self.content.color,
                icon=self.content.icon,
                data=self.content.data,
            ),
        )

    def to_dict(self):
        return {
            "id": self.overlay_id,
            "type": self.overlay_type.value,
            "anchor": self.anchor.value,
            "pos": {"x": self.position.x, "y": self.position.y},
            "offset": {"x": self.offset_x, "y": self.offset_y},
            "size": {"w": self.width, "h": self.height},
            "content": self.content.text,
            "opacity": self.opacity.value,
            "visible": self.is_visible,
            "persistent": self.is_persistent,
            "timing": {"start": self.start_frame, "end": self.end_frame},
            "order": self.layer_order,
        }

    @classmethod
    def from_dict(cls, data) -> "UIOverlayEntity":
        pos = data.get("pos", {})
        timing = data.get("timing", {})
        cfg = OverlayConfig(
            default_layer_order=data.get("order", 100),
            default_is_visible=data.get("visible", True),
            default_is_persistent=data.get("persistent", True),
        )
        return cls(
            overlay_id=data["id"],
            overlay_type=OverlayType(data.get("type", "label")),
            anchor=OverlayAnchor(data.get("anchor", "bottom_center")),
            position=ViewportCoordinate(x=pos.get("x", 0), y=pos.get("y", 0)),
            config=cfg,
            content=OverlayContent(text=data.get("content", "")),
            opacity=Opacity(value=data.get("opacity", 1.0)),
            start_frame=timing.get("start", 0),
            end_frame=timing.get("end", 0),
        )


# ── Overlay Stack ──


@dataclass
class OverlayStack:
    """Manages stacking order and visibility of UI overlays."""

    overlays: Sequence[UIOverlayEntity] = field(default_factory=list)

    def add(self, overlay: UIOverlayEntity) -> None:
        object.__getattribute__(self, "overlays").append(overlay)
        self._sort_by_order()

    def remove(self, overlay_id: OverlayIdentifier) -> bool:
        overlays = object.__getattribute__(self, "overlays")
        before = len(overlays)
        object.__setattr__(
            self, "overlays", [o for o in overlays if o.overlay_id != overlay_id]
        )
        return len(object.__getattribute__(self, "overlays")) < before

    def _sort_by_order(self) -> None:
        overlays = object.__getattribute__(self, "overlays")
        object.__setattr__(
            self, "overlays", sorted(overlays, key=lambda o: o.layer_order)
        )

    def get_visible_at(self, frame: FrameIndex) -> list[UIOverlayEntity]:
        return [
            o
            for o in object.__getattribute__(self, "overlays")
            if o.is_visible_at(frame)
        ]

    def get_by_type(self, overlay_type: OverlayType) -> list[UIOverlayEntity]:
        return [
            o
            for o in object.__getattribute__(self, "overlays")
            if o.overlay_type == overlay_type
        ]

    def clear_all(self) -> None:
        object.__setattr__(self, "overlays", [])


__all__ = [
    "CursorEntity",
    "UIOverlayEntity",
    "OverlayStack",
]

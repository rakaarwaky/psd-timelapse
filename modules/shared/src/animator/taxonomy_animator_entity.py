# PURPOSE: Animation entity: state, timing, keyframes

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TypeAlias

# Sibling imports (vertical slice)
from .taxonomy_animator_vo import (
    BrushSize,
    BrushPressure,
    BrushOpacity,
    DragSpeed,
    DragDistance,
    DragOffset,
)

# Cross-domain imports (from Animation domain)
from ..common.taxonomy_common_vo import (
    AnimationProgress,
    WorldCoordinate,
    Opacity,
    DragState,
    BrushState,
    BrushConfig,
    NarrativeMaskType,
)
from ..common.taxonomy_base_vo import BrushRevealMask

# ── Entity-local type aliases (wrap primitives per AES401) ──
PixelCoordinate: TypeAlias = float
Pressure: TypeAlias = float
LayerIdentifier: TypeAlias = str


# ── Reveal Mask Entity ──


@dataclass
class RevealMaskEntity:
    """Mutable entity for run-time reveal mask operations."""

    type: NarrativeMaskType = NarrativeMaskType.GRAYSCALE_ALPHA
    config: BrushConfig = field(default_factory=BrushConfig)
    current_alpha: Opacity = field(default_factory=Opacity.full)
    texture_source: str | None = None

    @property
    def is_dynamic(self) -> bool:
        return self.config.reveal_mask_dynamic

    @property
    def linked_to_actor(self) -> bool:
        return self.config.reveal_mask_linked_to_actor

    def to_contract(self) -> BrushRevealMask:
        return BrushRevealMask(
            mask_type="brush", opacity_value=self.current_alpha.value, enabled=True
        )


# ── Brush Entity ──


@dataclass
class BrushEntity:
    """Runtime brush entity managing position, state, and paint operations."""

    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    state: BrushState = BrushState.IDLE
    size: BrushSize = field(default_factory=BrushSize)
    opacity: BrushOpacity = field(default_factory=BrushOpacity)
    pressure: BrushPressure = field(default_factory=BrushPressure)
    target_layer_id: str | None = None
    paint_history: Sequence[WorldCoordinate] = field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return self.state in (BrushState.PAINTING, BrushState.HOVER)

    def move_to(self, x: PixelCoordinate, y: PixelCoordinate) -> None:
        object.__setattr__(self, "position", WorldCoordinate(x=x, y=y))

    def start_paint(self) -> None:
        if self.state in (BrushState.IDLE, BrushState.HOVER):
            object.__setattr__(self, "state", BrushState.PAINTING)

    def stop_paint(self) -> None:
        object.__setattr__(self, "state", BrushState.LIFTING)
        object.__setattr__(self, "paint_history", [])

    def apply_pressure(self, value: Pressure) -> None:
        object.__setattr__(self, "pressure", BrushPressure(value=value))

    def record_stroke(self, point: WorldCoordinate) -> None:
        if self.state == BrushState.PAINTING:
            object.__getattribute__(self, "paint_history").append(point)


# ── Drag Entity ──


@dataclass
class DragEntity:
    """Runtime drag entity managing layer repositioning."""

    state: DragState = DragState.IDLE
    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    target_layer_id: str | None = None
    drag_start: WorldCoordinate | None = None
    drag_offset: DragOffset = field(default_factory=DragOffset)
    config: BrushConfig = field(default_factory=BrushConfig)
    distance: DragDistance = field(default_factory=DragDistance)
    speed: DragSpeed = field(default_factory=DragSpeed.normal)
    progress: AnimationProgress = field(default_factory=AnimationProgress)

    @property
    def can_drag(self) -> bool:
        return self.state in (DragState.IDLE, DragState.HOVER)

    @property
    def is_dragging(self) -> bool:
        return self.state in (DragState.GRABBING, DragState.DROPPING)

    def start_drag(self, layer_id: LayerIdentifier, layer_x: PixelCoordinate, layer_y: PixelCoordinate) -> bool:
        if not self.can_drag:
            return False
        object.__setattr__(self, "target_layer_id", layer_id)
        object.__setattr__(self, "drag_start", self.position)
        offset_dx = self.position.x - layer_x
        offset_dy = self.position.y - layer_y
        object.__setattr__(self, "drag_offset", DragOffset(dx=offset_dx, dy=offset_dy))
        object.__setattr__(self, "state", DragState.GRABBING)
        return True

    def update_drag(self, x: PixelCoordinate, y: PixelCoordinate) -> None:
        if not self.is_dragging:
            return
        object.__setattr__(self, "position", WorldCoordinate(x=x, y=y))

    def stop_drag(self) -> WorldCoordinate | None:
        if not self.is_dragging:
            return None
        drop_position = self.position
        object.__setattr__(self, "state", DragState.DROPPING)
        object.__setattr__(self, "progress", AnimationProgress(value=0.0))
        return drop_position

    def complete_drop(self) -> None:
        object.__setattr__(self, "state", DragState.IDLE)
        object.__setattr__(self, "target_layer_id", None)
        object.__setattr__(self, "drag_start", None)
        object.__setattr__(self, "drag_offset", DragOffset())
        object.__setattr__(self, "speed", DragSpeed())
        object.__setattr__(self, "distance", DragDistance())
        object.__setattr__(self, "progress", AnimationProgress(value=0.0))

    def get_layer_position(self) -> tuple[float, float] | None:
        if not self.is_dragging:
            return None
        return self.drag_offset.apply_to(self.position.x, self.position.y)


__all__ = [
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
]

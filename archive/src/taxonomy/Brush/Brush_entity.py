"""Goal: Brush entity and drag operations — state management only."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

# Sibling imports (vertical slice)
from .Brush_vo import (
    BrushSize,
    BrushPressure,
    BrushOpacity,
    DragSpeed,
    DragDistance,
    DragOffset,
)

# Cross-domain imports (from Animation domain)
from src.taxonomy._01_value_objects.Animation_Frames import AnimationProgress

# Cross-domain imports (from Core/Spatial - will be reorganized later)
from src.taxonomy._01_value_objects.Spatial_Coordinates import WorldCoordinate
from src.taxonomy._01_value_objects.Core_Primitives import Opacity

# Domain primitives (shared enums)
from src.taxonomy._01_value_objects.Domain_Primitives import (
    DragState,
    BrushState,
    NarrativeMaskType,
    BrushRevealMask,
)

# Config (from Entity_Configs)
from src.taxonomy._01_value_objects.Entity_Configs import BrushConfig


# ── Reveal Mask Entity ──


@dataclass
class RevealMaskEntity:
    """Mutable entity for run-time reveal mask operations."""

    type: NarrativeMaskType = NarrativeMaskType.GRAYSCALE_ALPHA
    config: BrushConfig = field(default_factory=BrushConfig)
    current_alpha: Opacity = field(default_factory=Opacity.full)
    texture_source: Optional[str] = None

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
    target_layer_id: Optional[str] = None
    paint_history: List[WorldCoordinate] = field(default_factory=list)

    @property
    def is_active(self) -> bool:
        return self.state in (BrushState.PAINTING, BrushState.HOVER)

    def move_to(self, x: float, y: float) -> None:
        object.__setattr__(self, "position", WorldCoordinate(x=x, y=y))

    def start_paint(self) -> None:
        if self.state in (BrushState.IDLE, BrushState.HOVER):
            object.__setattr__(self, "state", BrushState.PAINTING)

    def stop_paint(self) -> None:
        object.__setattr__(self, "state", BrushState.LIFTING)
        object.__setattr__(self, "paint_history", [])

    def apply_pressure(self, value: float) -> None:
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
    target_layer_id: Optional[str] = None
    drag_start: Optional[WorldCoordinate] = None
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

    def start_drag(self, layer_id: str, layer_x: float, layer_y: float) -> bool:
        if not self.can_drag:
            return False
        object.__setattr__(self, "target_layer_id", layer_id)
        object.__setattr__(self, "drag_start", self.position)
        offset_dx = self.position.x - layer_x
        offset_dy = self.position.y - layer_y
        object.__setattr__(self, "drag_offset", DragOffset(dx=offset_dx, dy=offset_dy))
        object.__setattr__(self, "state", DragState.GRABBING)
        return True

    def update_drag(self, x: float, y: float) -> None:
        if not self.is_dragging:
            return
        object.__setattr__(self, "position", WorldCoordinate(x=x, y=y))

    def stop_drag(self) -> Optional[WorldCoordinate]:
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

    def get_layer_position(self) -> Optional[Tuple[float, float]]:
        if not self.is_dragging:
            return None
        return self.drag_offset.apply_to(self.position.x, self.position.y)


__all__ = [
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
]

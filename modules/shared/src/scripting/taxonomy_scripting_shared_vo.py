"""
Purpose: Shared scripting value objects — Bounds, Timeline, and common data shapes.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from modules.shared.src.common.taxonomy_common_vo import LayerId
from .taxonomy_scripting_constant import DEFAULT_FPS, VIDEO_WIDTH, VIDEO_HEIGHT


@dataclass(frozen=True)
class Bounds:
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0

    @property
    def area(self) -> float:
        return float(self.width * self.height)


@dataclass(frozen=True)
class Layer:
    id: Optional[LayerId] = field(default=None)
    name: str = "Layer"
    bounds: Bounds = field(default_factory=Bounds)
    opacity: float = 1.0
    visibility: bool = True
    z_index: int = 0


@dataclass(frozen=True)
class Document:
    canvas_width: int = VIDEO_WIDTH
    canvas_height: int = VIDEO_HEIGHT
    layers: List[Layer] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return self.canvas_width > 0 and self.canvas_height > 0 and len(self.layers) > 0


@dataclass(frozen=True)
class TimelineAction:
    layer_id: str = ""
    start_time: float = 0.0
    duration: float = 0.0
    reveal_style: str = "fade"


@dataclass(frozen=True)
class Timeline:
    fps: float = DEFAULT_FPS
    actions: List[TimelineAction] = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        if not self.actions:
            return 0.0
        return max((a.start_time + a.duration for a in self.actions), default=0.0)


__all__ = ["Bounds", "Layer", "Document", "TimelineAction", "Timeline"]

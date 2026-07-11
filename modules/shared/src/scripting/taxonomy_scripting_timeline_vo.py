# PURPOSE: Scripting timeline planning and actions.

from dataclasses import dataclass, field
from enum import StrEnum

class BrushPathType(StrEnum):
    STRAIGHT = "straight"
    CURVED = "curved"
    ARC = "arc"


class CameraType(StrEnum):
    FREE = "free"
    ORBIT = "orbit"
    DOLLY = "dolly"


@dataclass
class TimelineEntity:
    timeline_id: object = None
    duration: object = None
    frame_rate: object = None
    world_id: object = None
    actions: list = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        if not self.actions:
            return 0.0
        return max((a.start_time + a.duration for a in self.actions), default=0.0)

    def calculate_add_action(self, action: object) -> None:
        self.actions.append(action)


@dataclass
class TimelineAction:
    layer_id: object
    start_time: float
    duration: float
    reveal_style: object
    target_position: object = None


@dataclass
class ViewportEntity:
    id: object = None
    width: int = 1920
    height: int = 1080


@dataclass
class CameraAction:
    target_id: object
    action_type: str = "move"
    duration: float = 0.0
    easing: object = None
    metadata: dict = field(default_factory=dict)


@dataclass
class MotionPath:
    keyframes: list = field(default_factory=list)


@dataclass
class RenderSegment:
    segment_id: object
    start_frame: int
    end_frame: int
    active_layers: list = field(default_factory=list)
    complexity_score: float = 1.0
    estimated_render_time: float = 0.0
    memory_estimate_mb: float = 0.0
    tags: list = field(default_factory=list)


@dataclass
class SmartAction:
    layer_id: object
    reveal_style: object
    start_time: float
    duration: float
    target_position: object = None
    path_direction: object = None
    analysis: dict = field(default_factory=dict)
    brush_path_type: object = None


__all__ = [
    "BrushPathType",
    "CameraType",
    "TimelineEntity",
    "TimelineAction",
    "ViewportEntity",
    "CameraAction",
    "MotionPath",
    "RenderSegment",
    "SmartAction",
]
